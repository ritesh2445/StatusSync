from django import forms
from .models import StatusTemplate, StatusUpdate


DURATION_CHOICES = [
    ('15', '15 minutes'),
    ('30', '30 minutes'),
    ('60', '1 hour'),
    ('120', '2 hours'),
    ('custom', 'Custom duration (minutes)'),
]


class StatusCreateForm(forms.Form):
    """Form to create or edit a status update with duration."""

    category = forms.ChoiceField(
        choices=StatusUpdate.CATEGORY_CHOICES,
        initial=StatusUpdate.CATEGORY_BUSY,
        widget=forms.Select(attrs={'class': 'form-input'}),
    )
    message = forms.CharField(
        max_length=200,
        widget=forms.TextInput(
            attrs={'placeholder': 'e.g. In a meeting until 3:00 PM', 'class': 'form-input'}
        ),
    )
    duration_choice = forms.ChoiceField(
        choices=DURATION_CHOICES,
        initial='30',
        widget=forms.Select(attrs={'class': 'form-input', 'id': 'id_duration_choice'}),
    )
    custom_minutes = forms.IntegerField(
        required=False,
        min_value=1,
        max_value=1440,
        widget=forms.NumberInput(
            attrs={'placeholder': 'Minutes (1 - 1440)', 'class': 'form-input', 'id': 'id_custom_minutes'}
        ),
    )

    def clean(self):
        cleaned = super().clean()
        choice = cleaned.get('duration_choice')
        custom = cleaned.get('custom_minutes')
        if not choice:
            return cleaned
        if choice == 'custom':
            if not custom:
                self.add_error('custom_minutes', 'Please enter a custom duration in minutes.')
            else:
                cleaned['resolved_minutes'] = custom
        else:
            try:
                cleaned['resolved_minutes'] = int(choice)
            except (TypeError, ValueError):
                self.add_error('duration_choice', 'Please select a valid duration.')
        return cleaned


class StatusTemplateForm(forms.ModelForm):
    """Admin form to create or edit reusable status templates."""

    class Meta:
        model = StatusTemplate
        fields = ['title', 'category', 'message', 'default_duration_minutes', 'is_active']
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. Code Review', 'class': 'form-input'}),
            'category': forms.Select(attrs={'class': 'form-input'}),
            'message': forms.TextInput(attrs={'placeholder': 'e.g. Reviewing pull requests', 'class': 'form-input'}),
            'default_duration_minutes': forms.NumberInput(attrs={'min': 1, 'max': 1440, 'class': 'form-input'}),
        }
