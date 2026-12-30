from django import forms
from django.forms import inlineformset_factory
from .models import Examination, ExamParameter


def style(form):
    for field in form.fields.values():
        w = field.widget
        if isinstance(w, forms.CheckboxInput):
            w.attrs["class"] = "form-check-input"
        elif isinstance(w, forms.Select):
            w.attrs["class"] = "form-select"
        elif not isinstance(w, forms.CheckboxSelectMultiple):
            w.attrs["class"] = "form-control"


class ExaminationForm(forms.ModelForm):
    class Meta:
        model = Examination
        fields = ["code", "name", "category", "sample_type", "price", "actif"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style(self)


class ParameterForm(forms.ModelForm):
    class Meta:
        model = ExamParameter
        fields = ["unit", "ref_min", "ref_max"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style(self)

    def save(self, commit=True):
        obj = super().save(commit=False)
        if not obj.name and obj.examination_id:
            obj.name = obj.examination.name
        if commit:
            obj.save()
        return obj


ParameterFormSet = inlineformset_factory(
    Examination, ExamParameter, form=ParameterForm, extra=1, can_delete=False
)


class OrderForm(forms.Form):
    prescripteur = forms.CharField(label="Médecin prescripteur", max_length=150, required=False)
    notes = forms.CharField(label="Remarques", required=False, widget=forms.Textarea(attrs={"rows": 2}))
    examens = forms.ModelMultipleChoiceField(
        queryset=Examination.objects.filter(actif=True),
        error_messages={"required": "Sélectionnez au moins un examen."},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("prescripteur", "notes"):
            self.fields[name].widget.attrs["class"] = "form-control"
