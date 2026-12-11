from django import forms
from django.contrib.auth.models import User

from .models import UserProfile


class RegistrationForm(forms.Form):
    """User registration form with role selection."""

    full_name = forms.CharField(
        max_length=120,
        widget=forms.TextInput(attrs={'placeholder': 'e.g. Ritesh Sharma', 'class': 'form-input'}),
    )
    username = forms.CharField(
        max_length=50,
        widget=forms.TextInput(attrs={'placeholder': 'e.g. ritesh_s', 'class': 'form-input'}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'placeholder': 'you@example.com', 'class': 'form-input'}),
    )
    role = forms.ChoiceField(
        choices=[c for c in UserProfile.ROLE_CHOICES if c[0] != UserProfile.ROLE_ADMIN],
        initial=UserProfile.ROLE_MEMBER,
        widget=forms.Select(attrs={'class': 'form-input'}),
    )
    job_title = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'e.g. Software Developer (Optional)', 'class': 'form-input'}),
    )
    password = forms.CharField(
        min_length=6,
        widget=forms.PasswordInput(attrs={'placeholder': 'Minimum 6 characters', 'class': 'form-input'}),
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'placeholder': 'Re-enter password', 'class': 'form-input'}),
    )

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError('This username is already taken.')
        return username

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean(self):
        cleaned = super().clean()
        pw = cleaned.get('password')
        cpw = cleaned.get('confirm_password')
        if pw and cpw and pw != cpw:
            self.add_error('confirm_password', 'Passwords do not match.')
        return cleaned


class ProfileUpdateForm(forms.Form):
    """Allows users to update their personal profile details."""

    def __init__(self, *args, current_user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.current_user = current_user

    first_name = forms.CharField(
        max_length=60,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-input'}),
    )
    last_name = forms.CharField(
        max_length=60,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-input'}),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-input'}),
    )
    job_title = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'placeholder': 'e.g. Backend Engineer', 'class': 'form-input'}),
    )
    bio = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'Short bio about what you work on...', 'class': 'form-input'}),
    )

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        qs = User.objects.filter(email__iexact=email)
        if self.current_user is not None:
            qs = qs.exclude(pk=self.current_user.pk)
        if qs.exists():
            raise forms.ValidationError('Another account is already using this email address.')
        return email


class AdminUserManageForm(forms.Form):
    """Allows Admin to edit a user's profile, role, and active status."""

    first_name = forms.CharField(max_length=60, required=False, widget=forms.TextInput(attrs={'class': 'form-input'}))
    last_name = forms.CharField(max_length=60, required=False, widget=forms.TextInput(attrs={'class': 'form-input'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': 'form-input'}))
    role = forms.ChoiceField(choices=UserProfile.ROLE_CHOICES, widget=forms.Select(attrs={'class': 'form-input'}))
    job_title = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={'class': 'form-input'}))
    bio = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 2, 'class': 'form-input'}))
    is_active = forms.BooleanField(required=False)
