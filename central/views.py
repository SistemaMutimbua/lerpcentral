# central/views.py
from decimal import Decimal
from io import BytesIO
from datetime import datetime, timedelta

import qrcode
from django.shortcuts import render, redirect
from django.utils.timezone import now
from django.http import FileResponse, HttpResponse
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import (
    CentralUser, ClientSchool, LicensePlan, LicenseSubscription, Invoice,
    LicenseAlert, SystemLog, InstallationRequest, Pagamento, SaidaFinanceira,
    Movimentacao
)
from .serializer import (
    CentralUserSerializer, ClientSchoolSerializer, LicensePlanSerializer,
    LicenseSubscriptionSerializer, InvoiceSerializer, LicenseAlertSerializer,
    SystemLogSerializer, InstallationRequestSerializer, CustomTokenObtainPairSerializer,
    LogoutSerializer, ChangePasswordSerializer
)
from .permissions import IsFounder, IsMarketing, IsFinance, IsTech, IsSchoolAuthenticated
from .utils import gerar_pdf_fatura_profissional, get_caixa_aberto, gerar_fatura_pdf

# ========================================
# USUÁRIOS DA CENTRAL
# ========================================
class CentralUserViewSet(viewsets.ModelViewSet):
    queryset = CentralUser.objects.all()
    serializer_class = CentralUserSerializer
    permission_classes = [IsFounder]

    @action(detail=True, methods=['post'], permission_classes=[IsFounder])
    def reset_password(self, request, pk=None):
        user = self.get_object()
        code = '123456789'  # gerar random se quiser
        user.set_password(code)
        user.save()
        SystemLog.objects.create(user=request.user, action=f"Senha resetada para {user.name}")
        return Response({'detail': f"Código temporário enviado: {code}"})


# ========================================
# ESCOLAS CLIENTES
# ========================================
class ClientSchoolViewSet(viewsets.ModelViewSet):
    queryset = ClientSchool.objects.all()
    serializer_class = ClientSchoolSerializer
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=True, methods=['post'], permission_classes=[IsMarketing])
    def mark_reunion(self, request, pk=None):
        school = self.get_object()
        date_str = request.data.get('date')
        try:
            reunion_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except Exception:
            return Response({'detail': 'Data inválida'}, status=status.HTTP_400_BAD_REQUEST)

        conflict = ClientSchool.objects.filter(status='REUNION', license_start=reunion_date).exists()
        if conflict:
            return Response({'detail': 'Já existe reunião marcada nessa data'}, status=status.HTTP_400_BAD_REQUEST)

        school.status = 'REUNION'
        school.license_start = reunion_date
        school.save()
        SystemLog.objects.create(user=request.user, action=f"Reunião marcada para {school.name} em {date_str}")
        return Response({'detail': 'Reunião marcada'})

    @action(detail=True, methods=['post'], permission_classes=[IsMarketing])
    def close_deal(self, request, pk=None):
        school = self.get_object()
        school.status = 'CLOSED'
        school.nuit = request.data.get('nuit', school.nuit)
        school.contacts = request.data.get('contacts', school.contacts)
        school.location = request.data.get('location', school.location)
        school.license_type = request.data.get('license_type', school.license_type)
        school.payment_plan = request.data.get('payment_plan', school.payment_plan)
        school.license_start = now().date()

        plan_days = {'MONTHLY': 30, 'QUARTERLY': 90, 'SEMESTERLY': 180, 'YEARLY': 365}
        school.license_end = school.license_start + timedelta(days=plan_days.get(school.payment_plan, 30))
        school.save()

        # Gera fatura automaticamente
        license_plan = LicensePlan.objects.get(name=school.license_type)
        discounts = {"MONTHLY": Decimal('0.00'), "QUARTERLY": Decimal('0.05'),
                     "SEMESTERLY": Decimal('0.07'), "YEARLY": Decimal('0.10')}
        discount = discounts.get(school.payment_plan, Decimal('0.00'))
        base_price = license_plan.monthly_price
        rh_price = Decimal('3500.00') if license_plan.includes_rh else Decimal('0.00')
        installation_price = Decimal('2000.00')
        total = (base_price * (1 - discount)) + rh_price + installation_price

        fatura = Invoice.objects.create(
            school=school,
            license_plan=license_plan,
            amount=base_price,
            rh_module_price=rh_price,
            installation_price=installation_price,
            total=total,
            due_date=now().date() + timedelta(days=10)
        )

        SystemLog.objects.create(user=request.user, action=f"Negócio fechado e fatura gerada para {school.name}")

        # PDF opcional
        pdf_buffer = gerar_pdf_fatura_profissional(fatura)

        response = Response({'detail': 'Negócio fechado e fatura gerada'})
        response['Content-Disposition'] = f'attachment; filename=Fatura_{school.name}.pdf'
        response.content = pdf_buffer.getvalue()
        return response


# ========================================
# PLANOS DE LICENÇA
# ========================================
class LicensePlanViewSet(viewsets.ModelViewSet):
    queryset = LicensePlan.objects.all()
    serializer_class = LicensePlanSerializer
    permission_classes = [IsFounder]


class LicenseSubscriptionViewSet(viewsets.ModelViewSet):
    queryset = LicenseSubscription.objects.all()
    serializer_class = LicenseSubscriptionSerializer
    permission_classes = [permissions.IsAuthenticated]


# ========================================
# FATURAS / PAGAMENTOS
# ========================================
class InvoiceViewSet(viewsets.ModelViewSet):
    queryset = Invoice.objects.all()
    serializer_class = InvoiceSerializer
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=True, methods=['post'], permission_classes=[IsFinance|IsFounder])
    def pay(self, request, pk=None):
        invoice = self.get_object()
        if invoice.paid:
            return Response({'detail': 'Fatura já paga'}, status=status.HTTP_400_BAD_REQUEST)
        payment_method = request.data.get('method', 'CASH')
        invoice.paid = True
        invoice.paid_at = now()
        invoice.payment_method = payment_method
        invoice.save()
        SystemLog.objects.create(user=request.user,
                                 action=f"Fatura de {invoice.school.name} paga via {payment_method}",
                                 school=invoice.school)
        return Response({'detail': f'Fatura paga via {payment_method}', 'total': str(invoice.total)})


# ========================================
# ALERTAS DE LICENÇA
# ========================================
class LicenseAlertViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = LicenseAlert.objects.all()
    serializer_class = LicenseAlertSerializer
    permission_classes = [permissions.IsAuthenticated]


# ========================================
# LOGS DO SISTEMA
# ========================================
class SystemLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = SystemLog.objects.all()
    serializer_class = SystemLogSerializer
    permission_classes = [IsFounder]


# ========================================
# AUTENTICAÇÃO / JWT / LOGOUT / PASSWORD
# ========================================
class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.must_change_password = False
        user.save()
        return Response({"detail": "Senha alterada com sucesso"}, status=status.HTTP_200_OK)


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        SystemLog.objects.create(user=request.user, action_type='LOGOUT', description="Logout realizado")
        return Response({"detail": "Logout realizado com sucesso"}, status=status.HTTP_205_RESET_CONTENT)


# ========================================
# SINCRONIZAÇÃO ESCOLAS -> CENTRAL
# ========================================
class SchoolSyncView(APIView):
    permission_classes = [IsSchoolAuthenticated]

    def post(self, request):
        school = request.school
        # ===== Verificar licença =====
        if school.license_end and school.license_end < now().date():
            return Response({"license_valid": False, "can_add_students": False, "can_add_payments": False})

        students_count = request.data.get("students_count")
        payments_today = request.data.get("payments_today")

        SystemLog.objects.create(
            school=school,
            action_type="SYSTEM",
            description=f"Sync recebido. Alunos: {students_count}"
        )

        return Response({
            "license_valid": True,
            "can_add_students": school.can_add_students,
            "can_add_payments": school.can_add_payments,
            "server_time": now()
        })
