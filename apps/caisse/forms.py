from django import forms
from .models import Expense, Payment


def style(form):
    for field in form.fields.values():
        w = field.widget
        if isinstance(w, forms.Select):
            w.attrs["class"] = "form-select"
        else:
            w.attrs["class"] = "form-control"


class OpenForm(forms.Form):
    opening_amount = forms.IntegerField(label="Fond de caisse (KMF)", min_value=0, initial=0)


class CloseForm(forms.Form):
    counted_amount = forms.IntegerField(label="Espèces comptées en caisse (KMF)", min_value=0)
    note = forms.CharField(label="Remarque", required=False, max_length=250)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style(self)


class InvoiceForm(forms.Form):
    remise = forms.IntegerField(label="Remise (KMF)", min_value=0, initial=0, required=False)

    def __init__(self, *args, total=0, **kwargs):
        super().__init__(*args, **kwargs)
        self.total = total
        style(self)

    def clean_remise(self):
        v = self.cleaned_data.get("remise") or 0
        if v > self.total:
            raise forms.ValidationError("La remise ne peut pas dépasser le total.")
        return v


class PaymentForm(forms.Form):
    amount = forms.IntegerField(label="Montant (KMF)", min_value=1)
    method = forms.ChoiceField(label="Mode de paiement", choices=Payment.METHODS)
    reference = forms.CharField(label="Référence (facultatif)", required=False, max_length=60)


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ["libelle", "categorie", "amount"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style(self)
