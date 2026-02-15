# central/management/commands/check_license_alerts.py
from django.core.management.base import BaseCommand
from django.utils.timezone import now
from central.models import ClientSchool, LicenseAlert, SystemLog
from django.core.mail import send_mail

class Command(BaseCommand):
    help = 'Verifica alertas de licenças das escolas, aplica bloqueios, envia e-mails e gera logs'

    def handle(self, *args, **options):
        hoje = now().date()
        # Monitorar apenas escolas ativas ou bloqueadas (para alertas de renovação)
        escolas = ClientSchool.objects.filter(status__in=['ACTIVE', 'BLOCKED'])

        for escola in escolas:
            if not escola.license_end:
                continue

            dias_para_expiracao = (escola.license_end - hoje).days

            tipo_alerta = None
            msg = None

            # --- Determinar tipo de alerta e ação ---
            if dias_para_expiracao == 5:
                tipo_alerta = '5DAYS'
                msg = "Sua licença expira em 5 dias."
            elif dias_para_expiracao == 0:
                tipo_alerta = 'EXPIRED'
                msg = "Sua licença expira hoje."
            elif dias_para_expiracao == -5:
                tipo_alerta = 'BLOCK_STUDENTS'
                msg = "Novos alunos estão bloqueados devido à expiração da licença."
                escola.bloquear_alunos()
            elif dias_para_expiracao == -20:
                tipo_alerta = 'BLOCK_PAYMENTS'
                msg = "Novos pagamentos estão bloqueados devido à expiração da licença."
                escola.bloquear_pagamentos()

            if tipo_alerta:
                # Criar alerta se não existir
                alert, created = LicenseAlert.objects.get_or_create(
                    school=escola,
                    alert_type=tipo_alerta
                )

                # Registrar log padronizado
                SystemLog.objects.create(
                    user=None,
                    school=escola,
                    action=f"[{tipo_alerta}] {msg}",
                    created_at=now()
                )

                # Enviar e-mail se ainda não enviado
                if not alert.email_sent:
                    self.enviar_email(escola, msg)
                    alert.email_sent = True
                    alert.email_sent_at = now()  # registrar data/hora do envio
                    alert.save(update_fields=['email_sent', 'email_sent_at'])

                    SystemLog.objects.create(
                        user=None,
                        school=escola,
                        action=f"E-mail enviado sobre [{tipo_alerta}]",
                        created_at=now()
                    )

        self.stdout.write(self.style.SUCCESS(
            "✅ Verificação de licenças concluída com envio de e-mails e bloqueios aplicados."
        ))

    def enviar_email(self, escola, mensagem):
        """Envia e-mail para os contatos da escola"""
        recipient_list = [escola.contacts]  # Ajuste para o e-mail real do admin
        send_mail(
            subject="Alerta de Licença LERP",
            message=mensagem,
            from_email="no-reply@lerp.co.mz",
            recipient_list=recipient_list,
            fail_silently=False
        )
