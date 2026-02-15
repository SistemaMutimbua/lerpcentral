# central/utils/pdf_generator.py
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle, PageBreak
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from io import BytesIO
from .models import Invoice
from .qr_utils import gerar_qr

def gerar_pdf_fatura_profissional(fatura: Invoice):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )

    elements = []

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name='RightBold', alignment=2, fontName='Helvetica-Bold'))
    title_style = styles['Title']
    heading_style = styles['Heading2']
    normal_style = styles['Normal']

    # ====== LOGO ======
    try:
        logo = Image("static/images/lerp_logo.png")  # caminho do logo LERP
        logo.drawHeight = 2*cm
        logo.drawWidth = 6*cm
        elements.append(logo)
    except Exception:
        elements.append(Paragraph("LERP Logo", title_style))
    elements.append(Spacer(1, 12))

    # ====== Título ======
    elements.append(Paragraph("Fatura Oficial LERP", title_style))
    elements.append(Spacer(1, 12))

    # ====== Dados do Fornecedor ======
    elements.append(Paragraph("<b>Fornecedor:</b> Mutimbua Multi Serviços", normal_style))
    elements.append(Paragraph("<b>Nuit:</b> 11693005", normal_style))
    elements.append(Paragraph("<b>Local:</b> Bairro 29 de Setembro - Marracuene, Maputo, Moçambique", normal_style))
    elements.append(Paragraph("<b>Contactos:</b> 864428766 / 842323659", normal_style))
    elements.append(Paragraph("<b>Contas Bancárias:</b> 1236891136 ou 224145758", normal_style))
    elements.append(Spacer(1, 12))

    # ====== Dados da Escola ======
    elements.append(Paragraph(f"<b>Escola:</b> {fatura.school.name}", heading_style))
    elements.append(Paragraph(f"<b>Nuit:</b> {fatura.school.nuit}", normal_style))
    elements.append(Paragraph(f"<b>Contacto:</b> {fatura.school.contacts}", normal_style))
    elements.append(Paragraph(f"<b>Localização:</b> {fatura.school.location}, {fatura.school.district}, {fatura.school.province}", normal_style))
    elements.append(Spacer(1, 12))

    # ====== Tabela de Valores ======
    data = [
        ["Descrição", "Valor (MT)"],
        ["Licença", f"{fatura.amount:.2f}"],
        ["Módulo RH", f"{fatura.rh_module_price:.2f}"],
        ["Instalação e Formação", f"{fatura.installation_price:.2f}"],
        ["Total", f"{fatura.total:.2f}"]
    ]

    table = Table(data, hAlign='LEFT', colWidths=[350, 100])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.grey),
        ('TEXTCOLOR',(0,0),(-1,0),colors.whitesmoke),
        ('ALIGN',(1,1),(-1,-1),'RIGHT'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE',(0,0),(-1,-1),10),
        ('GRID', (0,0), (-1,-1), 0.5, colors.black),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 24))

    # ====== QR CODE ======
    qr_buffer = gerar_qr(f"https://lerp.co.mz/verificar/{fatura.id}")
    qr_img = Image(qr_buffer)
    qr_img.drawHeight = 4*cm
    qr_img.drawWidth = 4*cm
    qr_img.hAlign = 'RIGHT'
    elements.append(Paragraph("Verifique esta fatura escaneando o QR Code abaixo:", normal_style))
    elements.append(qr_img)
    elements.append(Spacer(1, 24))

    # ====== Assinatura do Fundador ======
    try:
        assinatura = Image("static/images/fundador_signature.png")
        assinatura.drawHeight = 2*cm
        assinatura.drawWidth = 6*cm
        assinatura.hAlign = 'LEFT'
        elements.append(Paragraph("Assinatura digital do Fundador:", normal_style))
        elements.append(assinatura)
    except Exception:
        elements.append(Paragraph("Assinatura digital do Fundador: ____________________", normal_style))

    # ====== Observações ======
    elements.append(Spacer(1, 12))
    elements.append(Paragraph("Observações:", heading_style))
    elements.append(Paragraph(
        "Esta fatura é oficialmente reconhecida. "
        "Caso a licença expire e não haja pagamento em 10 dias, novos alunos não poderão ser cadastrados. "
        "Após 20 dias sem pagamento, novos pagamentos serão bloqueados. "
        "O uso histórico do sistema não será bloqueado.", normal_style
    ))

    doc.build(elements)
    buffer.seek(0)
    return buffer
