from django import forms
from .models import NotificationSettings


class NotificationSettingsForm(forms.ModelForm):
    """Admin form to configure notification rules and Chrome extension settings."""

    class Meta:
        model = NotificationSettings
        fields = [
            'expiring_warning_minutes',
            'enable_expiry_alerts',
            'enable_idle_reminders',
            'polling_interval_seconds',
            'extension_enabled',
            'extension_announcement',
        ]
        widgets = {
            'expiring_warning_minutes': forms.NumberInput(attrs={'min': 1, 'max': 60, 'class': 'form-input'}),
            'polling_interval_seconds': forms.NumberInput(attrs={'min': 5, 'max': 120, 'class': 'form-input'}),
            'extension_announcement': forms.TextInput(attrs={'class': 'form-input'}),
        }
