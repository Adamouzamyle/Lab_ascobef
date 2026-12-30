from django import forms
from .models import Patient


class PatientForm(forms.ModelForm):
    class Meta:
        model = Patient
        fields = [
            "nom", "prenom", "sexe", "date_naissance", "telephone", "email",
            "adresse", "profession", "groupe_sanguin", "contact_urgence",
            "allergies", "antecedents",
        ]
        widgets = {
            "date_naissance": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "allergies": forms.Textarea(attrs={"rows": 2}),
            "antecedents": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            field.widget.attrs["class"] = css

    def clean(self):
        data = super().clean()
        nom, prenom, naissance = data.get("nom"), data.get("prenom"), data.get("date_naissance")
        if nom and prenom and naissance:
            doublons = Patient.objects.filter(
                nom__iexact=nom.strip(), prenom__iexact=prenom.strip(), date_naissance=naissance
            ).exclude(pk=self.instance.pk)
            if doublons.exists():
                existant = doublons.first()
                raise forms.ValidationError(
                    f"Ce patient existe déjà sous le numéro {existant.numero}. "
                    "Utilisez son dossier au lieu d'en créer un nouveau."
                )
        return data