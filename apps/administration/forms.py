import os
import re

from django import forms
from .models import LabSettings


class LabSettingsForm(forms.ModelForm):
    class Meta:
        model = LabSettings
        fields = ["nom", "slogan", "adresse", "telephone", "email", "logo", "couleur", "devise", "pied_document"]
        widgets = {
            "couleur": forms.TextInput(attrs={"type": "color"}),
            "pied_document": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            if not isinstance(f.widget, forms.ClearableFileInput):
                f.widget.attrs["class"] = "form-control"
        self.fields["couleur"].widget.attrs["class"] = "form-control form-control-color"

    def clean_couleur(self):
        c = self.cleaned_data["couleur"]
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", c):
            raise forms.ValidationError("Couleur invalide.")
        return c

    def clean_logo(self):
        f = self.cleaned_data.get("logo")
        if f and hasattr(f, "size"):
            ext = os.path.splitext(f.name)[1].lower()
            if ext not in (".png", ".jpg", ".jpeg", ".gif", ".webp"):
                raise forms.ValidationError("Format accepté : PNG, JPG, GIF ou WEBP.")
            if f.size > 2 * 1024 * 1024:
                raise forms.ValidationError("Le logo ne doit pas dépasser 2 Mo.")
        return f
