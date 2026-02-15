# lerpCentral/middlewares/csrf_dynamic.py

from django.conf import settings
from threading import Lock

class DynamicCSRFMiddleware:
    """
    Middleware que adiciona domínios das escolas ao CSRF_TRUSTED_ORIGINS
    **uma única vez** por startup, de forma thread-safe.
    """

    _csrf_origins_built = False
    _lock = Lock()

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not self._csrf_origins_built:
            with self._lock:
                if not self._csrf_origins_built:
                    self.build_csrf_origins()
                    self._csrf_origins_built = True

        response = self.get_response(request)
        return response

    def build_csrf_origins(self):
        origins = list(getattr(settings, 'CSRF_TRUSTED_ORIGINS', []))
        try:
            from escolas.models import Escola
            for escola in Escola.objects.all():
                if escola.dominio_local:
                    origins.append(f"http://{escola.dominio_local.strip()}")
                if escola.dominio_online:
                    origins.append(f"https://{escola.dominio_online.strip()}")
        except Exception as e:
            print(f"[CSRF Middleware] Não foi possível carregar domínios das escolas: {e}")

        settings.CSRF_TRUSTED_ORIGINS = origins
