import uuid
from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from django.contrib.auth.models import AbstractUser
from django.contrib.auth.hashers import make_password

# ==========================================
# USUÁRIO CENTRAL
# ==========================================
class CentralUser(AbstractUser):
    ROLE_CHOICES = (
        ('FOUNDER', 'Fundador'),
        ('MARKETING', 'Gestor Marketing'),
        ('FINANCE', 'Gestor Financeiro'),
        ('TECH', 'Técnico Desenvolvedor'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    must_change_password = models.BooleanField(default=False)

    def __str__(self):
        return self.username

# ==========================================
# ESCOLAS CLIENTES
# ==========================================
class ClientSchool(models.Model):
    name = models.CharField(max_length=255)
    nuit = models.CharField(max_length=50, blank=True, null=True)
    contacts = models.CharField(max_length=255, blank=True, null=True)
    location = models.CharField(max_length=255, blank=True, null=True)
    province = models.CharField(max_length=100, blank=True, null=True)
    district = models.CharField(max_length=100, blank=True, null=True)
    can_add_students = models.BooleanField(default=True)
    can_add_payments = models.BooleanField(default=True)
    status = models.CharField(max_length=20, default='ACTIVE')

    def bloquear_alunos(self):
        """Bloqueia novos alunos automaticamente"""
        self.can_add_students = False
        self.status = 'BLOCKED'
        self.save(update_fields=['can_add_students', 'status'])

        # Cria alerta e log
        LicenseAlert.objects.get_or_create(school=self, alert_type='BLOCK_STUDENTS')
        SystemLog.objects.create(
            user=None,
            school=self,
            action=f"Novos alunos bloqueados automaticamente",
            created_at=timezone.now()
        )

    def bloquear_pagamentos(self):
        """Bloqueia novos pagamentos automaticamente"""
        self.can_add_payments = False
        self.status = 'BLOCKED'
        self.save(update_fields=['can_add_payments', 'status'])

        # Cria alerta e log
        LicenseAlert.objects.get_or_create(school=self, alert_type='BLOCK_PAYMENTS')
        SystemLog.objects.create(
            user=None,
            school=self,
            action=f"Novos pagamentos bloqueados automaticamente",
            created_at=timezone.now()
        )

    def reativar_escola(self, user=None):
        """Usado pelo fundador para liberar bloqueios"""
        self.can_add_students = True
        self.can_add_payments = True
        self.status = 'ACTIVE'
        self.save(update_fields=['can_add_students', 'can_add_payments', 'status'])

        # Remove alertas de bloqueio existentes
        LicenseAlert.objects.filter(
            school=self,
            alert_type__in=['BLOCK_STUDENTS', 'BLOCK_PAYMENTS']
        ).delete()

        # Cria log
        SystemLog.objects.create(
            user=user,
            school=self,
            action=f"Escola reativada pelo fundador ({user.username if user else 'Sistema'})",
            created_at=timezone.now()
        )

    def __str__(self):
        return self.name

# ==========================================
# PLANOS E SUBSCRIÇÕES DE LICENÇA
# ==========================================
class LicensePlan(models.Model):
    name = models.CharField(max_length=50, unique=True)
    includes_rh = models.BooleanField(default=False)
    monthly_price = models.DecimalField(max_digits=10, decimal_places=2)
    max_students = models.IntegerField(default=500)

    def __str__(self):
        return self.name

class LicenseSubscription(models.Model):
    PERIOD_CHOICES = (
        ('MONTHLY', 'Mensal'),
        ('QUARTERLY', 'Trimestral'),
        ('SEMESTERLY', 'Semestral'),
        ('YEARLY', 'Anual'),
    )

    school = models.ForeignKey(ClientSchool, on_delete=models.CASCADE)
    license_plan = models.ForeignKey(LicensePlan, on_delete=models.CASCADE)
    period = models.CharField(max_length=10, choices=PERIOD_CHOICES, default='MONTHLY')
    start_date = models.DateTimeField(default=timezone.now)

    def period_days(self):
        return {
            'MONTHLY': 30,
            'QUARTERLY': 90,
            'SEMESTERLY': 180,
            'YEARLY': 365
        }.get(self.period, 30)

# ==========================================
# ALERTAS DE LICENÇA E BLOQUEIO
# ==========================================
class LicenseAlert(models.Model):
    ALERT_CHOICES = (
        ('5DAYS', '5 dias antes da expiração'),
        ('EXPIRED', 'Expiração hoje'),
        ('BLOCK_STUDENTS', 'Bloqueio de novos alunos'),
        ('BLOCK_PAYMENTS', 'Bloqueio de novos pagamentos'),
        ('SCHOOL_BLOCKED', 'Escola bloqueada por expiração'),
    )

    school = models.ForeignKey(ClientSchool, on_delete=models.CASCADE)
    alert_type = models.CharField(max_length=20, choices=ALERT_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    notified = models.BooleanField(default=False)
    email_sent = models.BooleanField(default=False)
    opened_by_admin = models.BooleanField(default=False)
    opened_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.school.name} - {self.alert_type}"

# ==========================================
# SOLICITAÇÃO DE INSTALAÇÃO
# ==========================================
class InstallationRequest(models.Model):
    STATUS_CHOICES = (
        ('PENDING', 'Pendente'),
        ('APPROVED', 'Aprovado'),
        ('REJECTED', 'Rejeitado'),
    )

    school_name = models.CharField(max_length=255)
    nuit = models.CharField(max_length=50)
    contacts = models.CharField(max_length=255)
    location = models.CharField(max_length=255)
    province = models.CharField(max_length=100)
    district = models.CharField(max_length=100)
    installation_code = models.CharField(max_length=50)

    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    requested_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        CentralUser,
        null=True, blank=True,
        on_delete=models.SET_NULL,
        limit_choices_to={'role__in': ['FOUNDER', 'MARKETING']},
        related_name='installation_approvals'
    )

    def __str__(self):
        return f"{self.school_name} ({self.status})"

# ==========================================
# FATURAS / PAGAMENTOS
# ==========================================
class Invoice(models.Model):
    school = models.ForeignKey(ClientSchool, on_delete=models.CASCADE)
    license_plan = models.ForeignKey(LicensePlan, on_delete=models.SET_NULL, null=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    rh_module_price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    installation_price = models.DecimalField(max_digits=10, decimal_places=2, default=2000.00)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    due_date = models.DateField()
    paid = models.BooleanField(default=False)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    qr_code_url = models.URLField(max_length=500, blank=True, null=True)
    payment_method = models.CharField(max_length=20, blank=True, null=True)

    def __str__(self):
      return f"Fatura {self.school.name} - {self.total} MT"




class SaidaFinanceira(models.Model):
    caixa = models.ForeignKey('Caixa', on_delete=models.CASCADE)
    valor = models.DecimalField(max_digits=12, decimal_places=2)
    descricao = models.TextField()
    data = models.DateTimeField(auto_now_add=True)
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f"Saída - {self.valor}"



class Pagamento(models.Model):
    invoice = models.ForeignKey('Invoice', on_delete=models.CASCADE, related_name='pagamentos')
    valor = models.DecimalField(max_digits=12, decimal_places=2)
    metodo_pagamento = models.CharField(max_length=50, null=True, blank=True)
    data_pagamento = models.DateTimeField(auto_now_add=True)
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f"Pagamento {self.valor} - {self.invoice.school.name}"


# ==========================================
# CAIXA E MOVIMENTAÇÃO
# ==========================================
class Caixa(models.Model):
    STATUS_CHOICES = (("ABERTO", "Aberto"), ("FECHADO", "Fechado"))

    data_abertura = models.DateTimeField(auto_now_add=True)
    data_fechamento = models.DateTimeField(null=True, blank=True)
    saldo_inicial = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_entradas = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_saidas = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    saldo_final = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="ABERTO")
    aberto_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    def calcular_saldo(self):
        self.saldo_final = self.saldo_inicial + self.total_entradas - self.total_saidas
        self.save()

    def fechar_caixa(self):
        self.calcular_saldo()
        self.status = "FECHADO"
        self.data_fechamento = timezone.now()
        self.save()

    def __str__(self):
        return f"Caixa {self.id} - {self.status}"

class Movimentacao(models.Model):
    TIPO_CHOICES = (("ENTRADA", "Entrada"), ("SAIDA", "Saída"))

    caixa = models.ForeignKey(Caixa, on_delete=models.CASCADE)
    tipo = models.CharField(max_length=10, choices=TIPO_CHOICES)
    valor = models.DecimalField(max_digits=12, decimal_places=2)
    descricao = models.TextField()
    data = models.DateTimeField(auto_now_add=True)
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return f"{self.tipo} - {self.valor}"

# ==========================================
# LOG DO SISTEMA
# ==========================================
class SystemLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    action = models.TextField()
    school = models.ForeignKey(ClientSchool, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.created_at} - {self.action[:50]}"
