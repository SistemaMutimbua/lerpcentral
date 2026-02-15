# central/utils.py

from django.utils import timezone
from decimal import Decimal
from io import BytesIO
from django.core.files.base import ContentFile

import qrcode
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch

from .models import Caixa, Invoice, SystemLog, ClientSchool, LicenseAlert

# ==========================================
# CAIXA
# ==========================================
def get_caixa_aberto(user):
    hoje = timezone.now().date()

    caixa = Caixa.objects.filter(
        data_abertura__date=hoje,
        status="ABERTO"
    ).first()

    if not caixa:
        caixa = Caixa.objects.create(
            saldo_inicial=0,
            aberto_por=user
        )

    return caixa

# ==========================================
# PDF DE FATURAS
# ==========================================
def gerar_fatura_pdf(fatura):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []

    styles = getSampleStyleSheet()
    normal = styles["Normal"]

    elements.append(Paragraph("MUTIMBUA MULTI SERVIÇO (E.I)", styles["Title"]))
    elements.append(Spacer(1, 12))

    elements.append(Paragraph(f"Fatura Nº: {fatura.numero}", normal))
    elements.append(Paragraph(f"Cliente: {fatura.cliente.nome}", normal))
    elements.append(Paragraph(f"Data: {fatura.data_emissao}", normal))
    elements.append(Spacer(1, 12))

    data = [
        ["Descrição", "Valor"],
        [fatura.descricao, str(fatura.valor)]
    ]

    tabela = Table(data, colWidths=[4 * inch, 2 * inch])
    tabela.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.grey),
        ('GRID', (0,0), (-1,-1), 1, colors.black)
    ]))

    elements.append(tabela)
    elements.append(Spacer(1, 20))
    elements.append(Paragraph(f"Total: {fatura.valor}", styles["Heading2"]))

    # Rodapé obrigatório
    elements.append(Spacer(1, 50))
    elements.append(Paragraph("lerp ms vs0002/1", normal))

    doc.build(elements)
    buffer.seek(0)

    return buffer

def gerar_pdf_fatura_profissional(fatura):
    """
    Função dedicada para "fatura profissional".
    Pode ser customizada no futuro, mas por enquanto
    usa o mesmo template de gerar_fatura_pdf.
    """
    return gerar_fatura_pdf(fatura)

# ==========================================
# QR CODE
# ==========================================
def gerar_qr(data):
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill="black", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name="qr.png")

# ==========================================
# CRIAÇÃO DE FATURA
# ==========================================
def create_invoice_for_school(school, license_plan, period):
    from datetime import timedelta, datetime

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
        due_date=datetime.now().date() + timedelta(days=10),
    )

    # Gera QR code para link de verificação
    qr_content = f"https://lerp.co.mz/verificar/{invoice.id}"
    qr_file = gerar_qr(qr_content)
    invoice.qr_code_url = f"/media/{qr_file.name}"
    invoice.save()

    # Log do sistema
    SystemLog.objects.create(
        user=None,
        action=f"Fatura gerada para {school.name} - Total: {total} MT",
        school=school
    )

    return invoice

# ==========================================
# ALERTAS DE LICENÇA
# ==========================================
def check_license_alerts():
    from django.utils.timezone import now
    today = now().date()
    schools = ClientSchool.objects.filter(status='ACTIVE')

    for school in schools:
        if not getattr(school, "license_end", None):
            continue

        delta = (school.license_end - today).days

        # Criar alertas
        if delta == 5:
            LicenseAlert.objects.create(school=school, alert_type='5DAYS')
        elif delta == 0:
            LicenseAlert.objects.create(school=school, alert_type='EXPIRED')

        # Bloqueios automáticos
        if delta <= -5:
            school.can_add_students = False
            if delta == -5:
                LicenseAlert.objects.create(school=school, alert_type='BLOCK_STUDENTS')

            if delta <= -20:
                school.can_add_payments = False
                if delta == -20:
                    LicenseAlert.objects.create(school=school, alert_type='BLOCK_PAYMENTS')

            if delta <= -30:
                school.status = 'BLOCKED'
                LicenseAlert.objects.create(school=school, alert_type='SCHOOL_BLOCKED')

            school.save()

# ==========================================
# REATIVAR ESCOLA
# ==========================================
def reactivate_school(school_id, user):
    school = ClientSchool.objects.get(pk=school_id)

    if user.role != 'FOUNDER':
        raise PermissionError("Apenas o fundador pode reativar escolas.")

    school.status = 'ACTIVE'
    school.can_add_students = True
    school.can_add_payments = True
    school.save()

    SystemLog.objects.create(
        user=user,
        action=f"Escola {school.name} reativada pelo fundador.",
        school=school
    )
