from django import forms
from .models import SchoolCentral, CentralUser, LicenseCentral

class SchoolForm(forms.ModelForm):
    class Meta:
        model = SchoolCentral
        fields = '__all__'

class LicenseForm(forms.ModelForm):
    class Meta:
        model = LicenseCentral
        fields = '__all__'

class CentralUserForm(forms.ModelForm):
    class Meta:
        model = CentralUser
        fields = '__all__'
