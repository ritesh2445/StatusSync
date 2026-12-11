from django import forms
from .models import Team


class TeamForm(forms.ModelForm):
    """Form to create or edit a team."""

    class Meta:
        model = Team
        fields = ['name', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'e.g. MCA Project Team Alpha', 'class': 'form-input'}),
            'description': forms.Textarea(
                attrs={'rows': 3, 'placeholder': 'Describe your team purpose...', 'class': 'form-input'}
            ),
        }


class JoinTeamForm(forms.Form):
    """Form for members to join a team using an invitation code."""

    invite_code = forms.CharField(
        max_length=12,
        widget=forms.TextInput(
            attrs={'placeholder': 'Enter 8-character code (e.g. A7K9P2QX)', 'class': 'form-input uppercase-input'}
        ),
    )

    def clean_invite_code(self):
        return self.cleaned_data['invite_code'].strip().upper()
