# central/urls.py

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CentralUserViewSet,
    ClientSchoolViewSet,
    InvoiceViewSet,
    LicenseAlertViewSet,
    SystemLogViewSet,
)
from .views_sync import SchoolSyncView

router = DefaultRouter()

# ==============================
# USUÁRIOS DA CENTRAL
# ==============================
router.register(r'users', CentralUserViewSet, basename='users')

# ==============================
# ESCOLAS CLIENTES
# ==============================
router.register(r'schools', ClientSchoolViewSet, basename='schools')

# ==============================
# FATURAS
# ==============================
router.register(r'invoices', InvoiceViewSet, basename='invoices')

# ==============================
# ALERTAS DE LICENÇA
# ==============================
router.register(r'alerts', LicenseAlertViewSet, basename='alerts')

# ==============================
# LOGS DO SISTEMA
# ==============================
router.register(r'logs', SystemLogViewSet, basename='logs')


urlpatterns = [
    path('', include(router.urls)),
    path('sync/school/', SchoolSyncView.as_view(), name='school-sync'),
]
