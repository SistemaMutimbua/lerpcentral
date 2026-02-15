from rest_framework import serializers
from .models import (
    CentralUser, InstallationRequest, ClientSchool,
    LicensePlan, LicenseSubscription, Invoice, LicenseAlert, SystemLog
)
from datetime import date, timedelta
from decimal import Decimal
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth.password_validation import validate_password


# ===========================
# USUÁRIOS DA CENTRAL
# ===========================
class CentralUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CentralUser
        fields = ['id', 'name', 'email', 'role', 'password']
        extra_kwargs = {
            'password': {'write_only': True},
        }

    def create(self, validated_data):
        # Aqui podemos hashear a senha
        user = super().create(validated_data)
        # user.password = hash_function(validated_data['password'])
        user.save()
        return user

    def update(self, instance, validated_data):
        # Permite atualização de senha com hash
        password = validated_data.pop('password', None)
        instance = super().update(instance, validated_data)
        if password:
            # instance.password = hash_function(password)
            instance.password = password
            instance.save()
        return instance


# ===========================
# SOLICITAÇÕES DE INSTALAÇÃO
# ===========================
class InstallationRequestSerializer(serializers.ModelSerializer):
    approved_by_name = serializers.CharField(source='approved_by.name', read_only=True)

    class Meta:
        model = InstallationRequest
        fields = [
            'id', 'school_name', 'nuit', 'contacts', 'location', 
            'province', 'district', 'installation_code', 
            'status', 'requested_at', 'approved_at', 'approved_by', 'approved_by_name'
        ]
        read_only_fields = ['status', 'requested_at', 'approved_at', 'approved_by', 'approved_by_name']







class ChangePasswordSerializer(serializers.Serializer):
    new_password = serializers.CharField(write_only=True)

    def validate_new_password(self, value):
        validate_password(value)
        return value



class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    def validate(self, attrs):
        self.token = attrs['refresh']
        return attrs

    def save(self, **kwargs):
        try:
            token = RefreshToken(self.token)
            token.blacklist()
        except Exception:
            raise serializers.ValidationError("Token inválido ou já expirado")

# ===========================
# ESCOLAS CLIENTES
# ===========================
class ClientSchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClientSchool
        fields = [
            'id', 'name', 'nuit', 'contacts', 'location',
            'province', 'district', 'license_type', 'payment_plan',
            'price', 'status', 'license_start', 'license_end',
            'can_add_students', 'can_add_payments', 'created_at', 'updated_at'
        ]
        read_only_fields = ['price', 'created_at', 'updated_at']

    def validate(self, attrs):
        """Validação de licença e plano de pagamento"""
        license_type = attrs.get('license_type', self.instance.license_type if self.instance else None)
        payment_plan = attrs.get('payment_plan', self.instance.payment_plan if self.instance else None)

        # Definindo preço base por tipo de licença
        license_prices = {
            'BASIC': Decimal('50'),
            'STANDARD': Decimal('50'),
            'PROFESSIONAL': Decimal('50'),
            'ENTERPRISE': Decimal('50'),
        }

        # Calcula preço total por aluno
        base_price = license_prices.get(license_type, Decimal('50')) * 100  # supondo 100 alunos padrão
        discounts = {
            'MONTHLY': Decimal('0.00'),
            'QUARTERLY': Decimal('0.05'),
            'SEMESTERLY': Decimal('0.07'),
            'YEARLY': Decimal('0.10')
        }
        discount = discounts.get(payment_plan, Decimal('0.00'))
        total_price = base_price * (1 - discount)

        attrs['price'] = total_price
        return attrs


# ===========================
# PLANOS DE LICENÇA
# ===========================
class LicensePlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = LicensePlan
        fields = ['id', 'name', 'includes_rh', 'monthly_price', 'max_students']


# ===========================
# SUBSCRIÇÃO DE LICENÇA
# ===========================
class LicenseSubscriptionSerializer(serializers.ModelSerializer):
    school_name = serializers.CharField(source='school.name', read_only=True)
    license_plan_name = serializers.CharField(source='license_plan.name', read_only=True)
    price = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = LicenseSubscription
        fields = ['id', 'school', 'school_name', 'license_plan', 'license_plan_name', 'period', 'start_date', 'price']

    def get_price(self, obj):
        discounts = {
            "MONTHLY": Decimal('0.00'),
            "QUARTERLY": Decimal('0.05'),
            "SEMESTERLY": Decimal('0.07'),
            "YEARLY": Decimal('0.10')
        }
        discount = discounts.get(obj.period, Decimal('0.00'))
        base_price = obj.license_plan.monthly_price
        rh_price = Decimal('3500.00') if obj.license_plan.includes_rh else Decimal('0.00')
        installation_price = Decimal('2000.00')
        total = (base_price * (1 - discount)) + rh_price + installation_price
        return total


# ===========================
# FATURAS / PAGAMENTOS
# ===========================
class InvoiceSerializer(serializers.ModelSerializer):
    school_name = serializers.CharField(source='school.name', read_only=True)
    license_plan_name = serializers.CharField(source='license_plan.name', read_only=True)

    class Meta:
        model = Invoice
        fields = [
            'id', 'school', 'school_name', 'license_plan', 'license_plan_name',
            'amount', 'rh_module_price', 'installation_price', 'total',
            'due_date', 'paid', 'paid_at', 'created_at'
        ]
        read_only_fields = ['total', 'created_at', 'school_name', 'license_plan_name']


# ===========================
# ALERTAS DE LICENÇA
# ===========================
class LicenseAlertSerializer(serializers.ModelSerializer):
    school_name = serializers.CharField(source='school.name', read_only=True)

    class Meta:
        model = LicenseAlert
        fields = ['id', 'school', 'school_name', 'alert_type', 'created_at', 'notified']
        read_only_fields = ['school_name', 'created_at', 'notified']


# ===========================
# LOGS DO SISTEMA
# ===========================
class SystemLogSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.name', read_only=True)
    school_name = serializers.CharField(source='school.name', read_only=True)

    class Meta:
        model = SystemLog
        fields = ['id', 'user', 'user_name', 'action', 'school', 'school_name', 'created_at']
        read_only_fields = ['user_name', 'school_name', 'created_at']


# central/serializers.py



class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)

        token['role'] = user.role
        token['username'] = user.username

        return token

    def validate(self, attrs):
        data = super().validate(attrs)

        data['role'] = self.user.role
        data['username'] = self.user.username
        data['must_change_password'] = self.user.must_change_password

        return data
