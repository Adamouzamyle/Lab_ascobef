from django import forms

from .models import EcbuResult, NfsResult, PvResult
from . import specs


def style(form):
    for f in form.fields.values():
        w = f.widget
        w.attrs["class"] = "form-select" if isinstance(w, forms.Select) else "form-control"


def _flat(spec):
    return [f for _, fields in spec for f, _, _ in fields]


class NfsForm(forms.ModelForm):
    class Meta:
        model = NfsResult
        fields = [f for f, _, _ in specs.NFS_COUNT] + [f for f, _ in specs.NFS_FORMULE] + ["commentaire"]
        widgets = {"commentaire": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style(self)


class EcbuForm(forms.ModelForm):
    class Meta:
        model = EcbuResult
        fields = _flat(specs.ECBU_SPEC) + ["commentaire"]
        widgets = {"commentaire": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style(self)


class PvForm(forms.ModelForm):
    class Meta:
        model = PvResult
        fields = _flat(specs.PV_SPEC) + ["commentaire"]
        widgets = {"commentaire": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        style(self)
