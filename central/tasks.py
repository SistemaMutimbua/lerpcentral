# Exemplo de tasks async (Celery)
from celery import shared_task
from .models import LicenseCentral

@shared_task
def expire_licenses():
    from django.utils.timezone import now
    LicenseCentral.objects.filter(end_date__lt=now()).update(type='EXPIRED')
