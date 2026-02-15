# central/admin.py

from django.contrib import admin
from django.utils.html import format_html
from django.urls import path
from django.shortcuts import redirect, get_object_or_404
from django.contrib import messages
from django.utils.timezone import now

from .models import (
    CentralUser, ClientSchool, LicensePlan,
    LicenseSubscription, InstallationRequest, LicenseAlert
)

# ===============================
# CSS Customizado para Admin
# ===============================
class CustomAdminMixin:
    class Media:
        css = {
            'all': ('central/css/admin_custom.css',)
        }

# ===============================
# InstallationRequest Admin
# ===============================
@admin.register(InstallationRequest)
class InstallationRequestAdmin(CustomAdminMixin, admin.ModelAdmin):
    list_display = ('school_name', 'status_badge', 'requested_at', 'approved_at', 'approved_by', 'action_buttons')
    list_filter = ('status',)
    search_fields = ('school_name',)
    ordering = ('-requested_at',)

    def status_badge(self, obj):
        colors = {'PENDING':'#f59e0b','APPROVED':'#10b981','REJECTED':'#ef4444'}
        color = colors.get(obj.status, '#6b7280')
        return format_html('<span class="badge" style="background-color:{}">{}</span>', color, obj.get_status_display())
    status_badge.short_description = 'Status'

    def action_buttons(self, obj):
        if obj.status == 'PENDING':
            return format_html(
                '<a class="btn-approve" href="{}">✔ Aprovar</a> '
                '<a class="btn-reject" href="{}">✖ Rejeitar</a>',
                f'{obj.id}/approve/', f'{obj.id}/reject/'
            )
        return ''
    action_buttons.short_description = 'Ações'

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('<int:pk>/approve/', self.admin_site.admin_view(self.approve_request)),
            path('<int:pk>/reject/', self.admin_site.admin_view(self.reject_request)),
        ]
        return custom_urls + urls

    def approve_request(self, request, pk):
        install = get_object_or_404(InstallationRequest, pk=pk)
        install.status = 'APPROVED'
        install.approved_at = now()
        install.approved_by = request.user
        install.save()
        self.message_user(request, "✅ Pedido aprovado!", level=messages.SUCCESS)
        return redirect(request.META.get('HTTP_REFERER'))

    def reject_request(self, request, pk):
        install = get_object_or_404(InstallationRequest, pk=pk)
        install.status = 'REJECTED'
        install.approved_at = now()
        install.approved_by = request.user
        install.save()
        self.message_user(request, "❌ Pedido rejeitado!", level=messages.WARNING)
        return redirect(request.META.get('HTTP_REFERER'))

# ===============================
# ClientSchool Admin
# ===============================
@admin.register(ClientSchool)
class ClientSchoolAdmin(CustomAdminMixin, admin.ModelAdmin):
    list_display = (
        'name', 'province', 'district',
        'status_badge', 'license_badge', 'students_badge', 'payments_badge',
        'last_alert', 'days_to_expire', 'action_buttons'
    )
    list_display_links = ('name',)
    list_filter = ('status','province','district')
    search_fields = ('name','nuit','contacts')
    ordering = ('status','name')
    actions = ['reactivate_selected_schools']

    # -------------------------------
    # Badges e Tooltips
    # -------------------------------
    def status_badge(self, obj):
        colors = {'PENDING':'#f59e0b','ACTIVE':'#10b981','BLOCKED':'#ef4444','CLOSED':'#6b7280','REUNION':'#3b82f6'}
        color = colors.get(obj.status,'#6b7280')
        return format_html('<span class="badge" style="background-color:{}">{}</span>', color, obj.get_status_display())
    status_badge.short_description = 'Status'

    def license_badge(self,obj):
        colors = {'BASIC':'#6b7280','STANDARD':'#3b82f6','PROFESSIONAL':'#8b5cf6','ENTERPRISE':'#f59e0b'}
        color = colors.get(obj.license_type,'#6b7280')
        price = getattr(obj,'price','N/A')
        expiry = obj.license_end.strftime("%d/%m/%Y") if obj.license_end else 'N/A'
        tooltip = f"Preço: {price} MT | Expira em: {expiry}"
        return format_html('<span class="badge" style="background-color:{}" title="{}">{}</span>', color, tooltip, obj.get_license_type_display())
    license_badge.short_description='Licença'

    def students_badge(self,obj):
        color = '#10b981' if obj.can_add_students else '#ef4444'
        status = 'Liberado' if obj.can_add_students else 'Bloqueado'
        return format_html('<span class="badge" style="background-color:{}">{}</span>', color, status)
    students_badge.short_description='Alunos'

    def payments_badge(self,obj):
        color = '#10b981' if obj.can_add_payments else '#ef4444'
        status = 'Liberado' if obj.can_add_payments else 'Bloqueado'
        return format_html('<span class="badge" style="background-color:{}">{}</span>', color, status)
    payments_badge.short_description='Pagamentos'

    def last_alert(self,obj):
        alerta = obj.licensealert_set.order_by('-created_at').first()
        if alerta:
            return format_html('<span title="E-mail enviado: {}">{}</span>', 'Sim' if alerta.email_sent else 'Não', alerta.alert_type)
        return '-'
    last_alert.short_description='Último alerta'

    def days_to_expire(self,obj):
        if obj.license_end:
            delta=(obj.license_end-now().date()).days
            return delta
        return '-'
    days_to_expire.short_description='Dias p/ expirar'

    # -------------------------------
    # Botões de ação
    # -------------------------------
    def action_buttons(self,obj):
        buttons = ''
        if obj.status=='PENDING':
            buttons += format_html('<a class="btn-approve" href="{}">✔ Aprovar</a>',f'{obj.id}/approve/')
            buttons += format_html('<a class="btn-reject" href="{}">✖ Rejeitar</a>',f'{obj.id}/reject/')
        if obj.status=='BLOCKED':
            buttons += format_html('<a class="btn-reactivate" href="{}">🔄 Reativar</a>',f'{obj.id}/reactivate/')
        return buttons
    action_buttons.short_description='Ações'

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('<int:pk>/approve/', self.admin_site.admin_view(self.approve_school)),
            path('<int:pk>/reject/', self.admin_site.admin_view(self.reject_school)),
            path('<int:pk>/reactivate/', self.admin_site.admin_view(self.reactivate_school)),
        ]
        return custom_urls + urls

    def approve_school(self, request, pk):
        school = get_object_or_404(ClientSchool, pk=pk)
        school.status='ACTIVE'
        school.save()
        self.message_user(request,f"✅ Escola {school.name} aprovada!",level=messages.SUCCESS)
        return redirect(request.META.get('HTTP_REFERER'))

    def reject_school(self, request, pk):
        school = get_object_or_404(ClientSchool, pk=pk)
        school.status='REJECTED'
        school.save()
        self.message_user(request,f"❌ Escola {school.name} rejeitada!",level=messages.WARNING)
        return redirect(request.META.get('HTTP_REFERER'))

    def reactivate_school(self, request, pk):
        school = get_object_or_404(ClientSchool, pk=pk)
        school.reativar_escola()
        self.message_user(request,f"🔄 Escola {school.name} reativada!",level=messages.SUCCESS)
        return redirect(request.META.get('HTTP_REFERER'))

    def reactivate_selected_schools(self, request, queryset):
        count=0
        for school in queryset.filter(status='BLOCKED'):
            school.reativar_escola()
            count+=1
        self.message_user(request,f"🔄 {count} escola(s) reativada(s)!",level=messages.SUCCESS)
    reactivate_selected_schools.short_description="Reativar escolas bloqueadas selecionadas"

# ===============================
# CentralUser Admin
# ===============================
@admin.register(CentralUser)
class CentralUserAdmin(CustomAdminMixin, admin.ModelAdmin):
    list_display = ('username','email','role','active_badge','reset_password_button')
    search_fields=('username','email')

    def active_badge(self,obj):
        color='#10b981' if obj.is_active else '#ef4444'
        status='Ativo' if obj.is_active else 'Inativo'
        return format_html('<span class="badge" style="background-color:{}">{}</span>',color,status)
    active_badge.short_description='Status'

    def reset_password_button(self,obj):
        return format_html('<a class="btn-reset" href="{}">🔑 Resetar Senha</a>',f'{obj.id}/reset-password/')
    reset_password_button.short_description='Senha'

    def get_urls(self):
        urls = super().get_urls()
        return [path('<int:pk>/reset-password/', self.admin_site.admin_view(self.reset_password))] + urls

    def reset_password(self, request, pk):
        user = get_object_or_404(CentralUser, pk=pk)
        user.set_password('NovaSenhaForte123!')
        user.save()
        self.message_user(request,f"✅ Senha de {user.username} resetada!",level=messages.SUCCESS)
        return redirect(request.META.get('HTTP_REFERER'))

# ===============================
# Licenses
# ===============================
admin.site.register(LicensePlan)
admin.site.register(LicenseSubscription)
admin.site.register(LicenseAlert)
