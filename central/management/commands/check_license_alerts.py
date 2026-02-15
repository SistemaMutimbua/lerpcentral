# central/management/commands/check_license_alerts.py
from django.core.management.base import BaseCommand
from django.utils.timezone import now
from central.models import ClientSchool, LicenseAlert, SystemLog
from django.core.mail import send_mail
from datetime import timedelta

class Command(BaseCommand):
    help = 'Verifica alertas de licenças das escolas, envia e-mails e gera logs'

    def handle(self, *args, **options):
        hoje = now().date()
        escolas = ClientSchool.objects.filter(status__in=['ACTIVE', 'BLOCKED', 'CLOSED'])

        for escola in escolas:
            if not escola.license_end:
                continue

            dias_para_expiracao = (escola.license_end - hoje).days

            # Determinar tipo de alerta
            tipo_alerta = None
            msg = None

            if dias_para_expiracao == 5:
                tipo_alerta = '5DAYS'
                msg = f"Sua licença expira em 5 dias."
            elif dias_para_expiracao == 0:
                tipo_alerta = 'EXPIRED'
                msg = f"Sua licença expira hoje."
            elif dias_para_expiracao == -5:
                tipo_alerta = 'BLOCK_STUDENTS'
                msg = f"Novos alunos estão bloqueados devido à expiração da licença."
                escola.bloquear_alunos()
            elif dias_para_expiracao == -20:
                tipo_alerta = 'BLOCK_PAYMENTS'
                msg = f"Novos pagamentos estão bloqueados devido à expiração da licença."
                escola.bloquear_pagamentos()

            if tipo_alerta:
                # Criar alerta, se ainda não existir
                alert, created = LicenseAlert.objects.get_or_create(
                    school=escola,
                    alert_type=tipo_alerta
                )

                # Registrar log
                SystemLog.objects.create(
                    user=None,
                    action=f"Alerta '{tipo_alerta}' gerado para {escola.name}: {msg}",
                    school=escola
                )

                # Enviar e-mail se ainda não enviado
                if not alert.email_sent:
                    self.enviar_email(escola, msg)
                    alert.email_sent = True
                    alert.save()
                    SystemLog.objects.create(
                        user=None,
                        action=f"E-mail enviado para {escola.name} sobre '{tipo_alerta}'",
                        school=escola
                    )

        self.stdout.write(self.style.SUCCESS("Verificação de licenças concluída com envio de e-mails e bloqueios aplicados."))

    def enviar_email(self, escola, mensagem):
        """Envia e-mail para os contatos da escola"""
        recipient_list = [escola.contacts]  # Ajuste aqui para o e-mail real do admin
        send_mail(
            subject="Alerta de Licença LERP",
            message=mensagem,
            from_email="no-reply@lerp.co.mz",
            recipient_list=recipient_list,
            fail_silently=False
        )
