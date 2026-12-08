"""Forms for registration, login and profile editing."""

from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from .models import User


class RegistrationForm(forms.ModelForm):
    """Registration form with password confirmation."""

    password = forms.CharField(
        label=_("Пароль"),
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        min_length=8,
    )
    password_repeat = forms.CharField(
        label=_("Повторите пароль"),
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "middle_name", "email")

    def clean_email(self):
        return self.cleaned_data["email"].lower()

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        repeat = cleaned_data.get("password_repeat")
        if password and repeat and password != repeat:
            raise ValidationError("Пароли не совпадают.")
        if password:
            validate_password(password)
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user


class LoginForm(forms.Form):
    """Login form accepting email and password."""

    email = forms.EmailField(label=_("Email"))
    password = forms.CharField(
        label=_("Пароль"),
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )


class ProfileEditForm(forms.ModelForm):
    """Editing of personal data on the profile page."""

    class Meta:
        model = User
        fields = (
            "first_name",
            "last_name",
            "middle_name",
            "email",
            "phone",
            "github_username",
            "avatar",
            "bio",
        )
        widgets = {"bio": forms.Textarea(attrs={"rows": 4})}

    def clean_email(self):
        return self.cleaned_data["email"].lower()
