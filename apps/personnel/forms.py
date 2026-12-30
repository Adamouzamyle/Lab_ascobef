from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password

from apps.accounts.models import Module, Role
from .models import Employee

User = get_user_model()


def is_admin(user):
    return user.is_superuser or user.can_access("administration")


def style(form):
    for field in form.fields.values():
        w = field.widget
        if isinstance(w, forms.CheckboxInput):
            w.attrs["class"] = "form-check-input"
        elif isinstance(w, forms.Select):
            w.attrs["class"] = "form-select"
        elif not isinstance(w, forms.CheckboxSelectMultiple):
            w.attrs["class"] = "form-control"


class EmployeeForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = ["nom", "prenom", "sexe", "date_naissance", "telephone", "email", "adresse",
                  "fonction", "service", "date_embauche", "actif"]
        widgets = {
            "date_naissance": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "date_embauche": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style(self)


class AccountForm(forms.Form):
    username = forms.CharField(label="Identifiant de connexion", max_length=150)
    role = forms.ModelChoiceField(label="Rôle", queryset=Role.objects.all())
    password1 = forms.CharField(label="Mot de passe provisoire", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirmer le mot de passe", widget=forms.PasswordInput)

    def __init__(self, *args, request_user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if request_user is not None and not is_admin(request_user):
            self.fields["role"].queryset = Role.objects.exclude(modules__code="administration")
        style(self)

    def clean_username(self):
        u = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=u).exists():
            raise forms.ValidationError("Cet identifiant existe déjà.")
        return u

    def clean(self):
        data = super().clean()
        p1, p2 = data.get("password1"), data.get("password2")
        if p1 and p2:
            if p1 != p2:
                self.add_error("password2", "Les deux mots de passe sont différents.")
            else:
                try:
                    validate_password(p1)
                except forms.ValidationError as e:
                    self.add_error("password1", e)
        return data


class PasswordForm(forms.Form):
    password1 = forms.CharField(label="Nouveau mot de passe", widget=forms.PasswordInput)
    password2 = forms.CharField(label="Confirmer le mot de passe", widget=forms.PasswordInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style(self)

    def clean(self):
        data = super().clean()
        p1, p2 = data.get("password1"), data.get("password2")
        if p1 and p2:
            if p1 != p2:
                self.add_error("password2", "Les deux mots de passe sont différents.")
            else:
                try:
                    validate_password(p1)
                except forms.ValidationError as e:
                    self.add_error("password1", e)
        return data


class RoleForm(forms.ModelForm):
    class Meta:
        model = Role
        fields = ["name", "description", "modules", "can_validate"]
        widgets = {"modules": forms.CheckboxSelectMultiple}

    def __init__(self, *args, request_user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if request_user is not None and not is_admin(request_user):
            self.fields["modules"].queryset = Module.objects.exclude(code="administration")
        style(self)