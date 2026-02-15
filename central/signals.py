# central/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.timezone import now
from decimal import Decimal
from datetime import timedelta

from .models import (
    InstallationRequest, SystemLog, ClientSchool,
    LicenseAlert, Invoice
)

# ========================
# LOG AUTOMÁTICO DE INSTALLATION REQUEST
# ========================
@receiver(post_save, sender=InstallationRequest)
def installation_request_logger(sender, instance, created, **kwargs):
    user = instance.approved_by if instance.approved_by else None

    if created:
        SystemLog.objects.create(
            user=user,
            action=f"Nova solicitação de instalação: {instance.school_name} - Status: {instance.status}",
            school=None
        )
    elif instance.status == 'APPROVED':
        SystemLog.objects.create(
            user=user,
            action=f"Instalação aprovada para {instance.school_name}",
            school=None
        )

# ========================
# GERAR TOKEN AUTOMÁTICO PARA ESCOLA
# ========================
@receiver(post_save, sender=ClientSchool)
def create_school_token(sender, instance, created, **kwargs):
    if created and not instance.api_token:
        instance.generate_api_token()
        instance.save()  # garante que o token seja salvo

# ========================
# GERAR FATURA AUTOMÁTICA
# ========================
def create_invoice_for_school(school, license_plan, period):
    discounts = {
        "MONTHLY": Decimal('0.00'),
        "QUARTERLY": Decimal('0.05'),
        "SEMESTERLY": Decimal('0.07'),
        "YEARLY": Decimal('0.10')
    }
    discount = discounts.get(period, Decimal('0.00'))

    base_price = license_plan.monthly_price
    rh_price = Decimal('3500.00') if license_plan.includes_rh else Decimal('0.00')
    installation_price = Decimal('2000.00')
    total = (base_price * (1 - discount)) + rh_price + installation_price

    invoice = Invoice.objects.create(
        school=school,
        license_plan=license_plan,
        amount=base_price,
        rh_module_price=rh_price,
        installation_price=installation_price,
        total=total,
        due_date=now().date() + timedelta(days=10)
    )

    SystemLog.objects.create(
        user=None,
        action=f"Fatura gerada para {school.name} - Total: {total} MT",
        school=school
    )

    return invoice

# ========================
# ALERTAS DE LICENÇA E BLOQUEIOS AUTOMÁTICOS
# ========================
def check_license_alerts():
    today = now().date()
    schools = ClientSchool.objects.filter(status='CLOSED')

    for school in schools:
        if not school.license_end:
            continue

        delta = (school.license_end - today).days

        # 5 dias antes do fim da licença
        if delta == 5 and not LicenseAlert.objects.filter(school=school, alert_type="5DAYS").exists():
            LicenseAlert.objects.create(school=school, alert_type="5DAYS")

        # Dia do vencimento
        elif delta == 0 and not LicenseAlert.objects.filter(school=school, alert_type="EXPIRED").exists():
            LicenseAlert.objects.create(school=school, alert_type="EXPIRED")

        # 5 dias após expiração → bloqueio de alunos
        elif delta == -5 and not LicenseAlert.objects.filter(school=school, alert_type="BLOCK_STUDENTS").exists():
            LicenseAlert.objects.create(school=school, alert_type="BLOCK_STUDENTS")
            school.can_add_students = False
            school.save()

        # 20 dias após expiração → bloqueio de pagamentos
        elif delta == -20 and not LicenseAlert.objects.filter(school=school, alert_type="BLOCK_PAYMENTS").exists():
            LicenseAlert.objects.create(school=school, alert_type="BLOCK_PAYMENTS")
            school.can_add_payments = False
            school.save()
