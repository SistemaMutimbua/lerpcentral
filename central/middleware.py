from .models import SystemLog
from django.utils.deprecation import MiddlewareMixin


class AuditMiddleware(MiddlewareMixin):

    def process_response(self, request, response):

        # Só auditar usuários autenticados
        if request.user.is_authenticated:

            # Ignorar rotas muito técnicas
            if request.path.startswith('/admin'):
                return response

            action_type = None

            if request.method == 'POST':
                action_type = 'CREATE'
            elif request.method == 'PUT' or request.method == 'PATCH':
                action_type = 'UPDATE'
            elif request.method == 'DELETE':
                action_type = 'DELETE'

            if action_type and response.status_code < 400:
                SystemLog.objects.create(
                    user=request.user,
                    action_type=action_type,
                    description=f"{request.method} em {request.path}",
                    ip_address=self.get_client_ip(request)
                )

            if response.status_code == 403:
                SystemLog.objects.create(
                    user=request.user,
                    action_type='ACCESS_DENIED',
                    description=f"Tentativa de acesso negado em {request.path}",
                    ip_address=self.get_client_ip(request)
                )

        return response

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0]
        return request.META.get('REMOTE_ADDR')
