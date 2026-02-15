# central/permissions.py
from rest_framework import permissions
from rest_framework.permissions import BasePermission

from .models import ClientSchool


class IsFounder(permissions.BasePermission):
    def has_permission(self, request, view):
        return hasattr(request.user, 'role') and request.user.role == 'FOUNDER'

class IsMarketing(permissions.BasePermission):
    def has_permission(self, request, view):
        return hasattr(request.user, 'role') and request.user.role == 'MARKETING'

class IsFinance(permissions.BasePermission):
    def has_permission(self, request, view):
        return hasattr(request.user, 'role') and request.user.role == 'FINANCE'

class IsTech(permissions.BasePermission):
    def has_permission(self, request, view):
        return hasattr(request.user, 'role') and request.user.role == 'TECH'






class IsSchoolAuthenticated(BasePermission):

    def has_permission(self, request, view):

        token = request.headers.get('X-SCHOOL-TOKEN')

        if not token:
            return False

        school = ClientSchool.objects.filter(api_token=token).first()

        if not school:
            return False

        request.school = school
        return True



class MustChangePasswordPermission(BasePermission):
    """
    Bloqueia todas as rotas se o usuário precisar trocar senha.
    """

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False

        # Permitir acesso apenas ao endpoint de troca de senha
        if request.user.must_change_password:
            return request.path.endswith('/change-password/')

        return True
