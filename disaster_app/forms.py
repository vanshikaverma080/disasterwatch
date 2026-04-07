from django import forms
from django.contrib.auth.models import User
from .models import (
    Alert,
    UserProfile,
    SubscriptionAlert,
    DisasterReport,
    OperationalPlan,
    ResourceRequest,
    EmergencyShelter,
    SosRequest,
)


class LoginForm(forms.Form):
    username = forms.CharField(
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'})
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'})
    )


class RegisterForm(forms.ModelForm):
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Password'})
    )
    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm Password'})
    )

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Username'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get('password1')
        p2 = cleaned_data.get('password2')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("Passwords don't match.")
        return cleaned_data


class AlertForm(forms.ModelForm):
    class Meta:
        model = Alert
        fields = ['disaster_type', 'title', 'description', 'location',
                  'latitude', 'longitude', 'risk_level', 'status', 'is_public']
        widgets = {
            'disaster_type': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Alert title'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'location': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Location name'}),
            'latitude': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
            'longitude': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
            'risk_level': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class ReportForm(forms.ModelForm):
    class Meta:
        model = DisasterReport
        fields = ['disaster_type', 'title', 'description', 'location',
                  'latitude', 'longitude', 'risk_level', 'contact_email',
                  'contact_phone', 'people_affected', 'infrastructure_impact',
                  'urgent_support_needed', 'image']
        widgets = {
            'disaster_type': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'latitude': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
            'longitude': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
            'risk_level': forms.Select(attrs={'class': 'form-select'}),
            'contact_email': forms.EmailInput(attrs={'class': 'form-control'}),
            'contact_phone': forms.TextInput(attrs={'class': 'form-control'}),
            'people_affected': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'infrastructure_impact': forms.TextInput(attrs={'class': 'form-control'}),
            'urgent_support_needed': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
        }


class ProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['bio', 'location', 'phone', 'organization', 'department', 'receive_weekly_digest', 'role', 'avatar']
        widgets = {
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'organization': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.TextInput(attrs={'class': 'form-control'}),
            'receive_weekly_digest': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'role': forms.Select(attrs={'class': 'form-select'}),
            'avatar': forms.FileInput(attrs={'class': 'form-control'}),
        }


class SubscriptionForm(forms.ModelForm):
    class Meta:
        model = SubscriptionAlert
        fields = ['disaster_type', 'min_risk_level', 'location_keyword', 'email_notify', 'notify_on_resolution']
        widgets = {
            'disaster_type': forms.Select(attrs={'class': 'form-select'}),
            'min_risk_level': forms.Select(attrs={'class': 'form-select'}),
            'location_keyword': forms.TextInput(attrs={'class': 'form-control'}),
            'email_notify': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'notify_on_resolution': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class OperationalPlanForm(forms.ModelForm):
    class Meta:
        model = OperationalPlan
        fields = ['title', 'phase', 'priority', 'status', 'summary', 'location', 'progress', 'due_date']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'phase': forms.Select(attrs={'class': 'form-select'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'summary': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'progress': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100}),
            'due_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }


class ResourceRequestForm(forms.ModelForm):
    class Meta:
        model = ResourceRequest
        fields = ['title', 'resource_type', 'quantity', 'unit', 'location', 'status', 'notes']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'resource_type': forms.Select(attrs={'class': 'form-select'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'unit': forms.TextInput(attrs={'class': 'form-control'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class EmergencyShelterForm(forms.ModelForm):
    class Meta:
        model = EmergencyShelter
        fields = ['name', 'location', 'latitude', 'longitude', 'capacity', 'occupancy', 'contact_number', 'medical_support', 'food_available', 'power_backup', 'is_active', 'notes']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'latitude': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
            'longitude': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
            'capacity': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'occupancy': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'contact_number': forms.TextInput(attrs={'class': 'form-control'}),
            'medical_support': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'food_available': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'power_backup': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class SosRequestForm(forms.ModelForm):
    class Meta:
        model = SosRequest
        fields = ['name', 'phone', 'location', 'people_at_risk', 'message', 'shelter']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'location': forms.TextInput(attrs={'class': 'form-control'}),
            'people_at_risk': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'message': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'shelter': forms.Select(attrs={'class': 'form-select'}),
        }
