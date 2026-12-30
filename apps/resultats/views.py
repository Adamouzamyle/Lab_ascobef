from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.accounts.decorators import module_required
from apps.analyses.models import OrderItem
from . import specs
from .forms import EcbuForm, NfsForm, PvForm
from .models import AntibioticResult, EcbuResult, NfsResult, PvResult

MODELS = {"NFS": NfsResult, "ECBU": EcbuResult, "PV": PvResult}
SIR = ("S", "I", "R")


def _override(user):
    return user.is_superuser or user.can_access("administration")


def _sex(patient):
    return "F" if str(getattr(patient, "sexe", "")).upper().startswith("F") else "M"


def _age_days(patient, order):
    born = getattr(patient, "date_naissance", None)
    if not born:
        return 30 * 365
    return max((timezone.localtime(order.created_at).date() - born).days, 0)


def _sync_status(order):
    if order.status == "ANNULE":
        return
    item_ids = list(order.items.values_list("id", flat=True))
    saved, valid = set(), set()
    for model in MODELS.values():
        for iid, ok in model.objects.filter(item__order=order).values_list("item_id", "valide"):
            saved.add(iid)
            if ok:
                valid.add(iid)
    if item_ids and set(item_ids) <= valid:
        new = "VALIDE"
    elif saved:
        new = "SAISI"
    else:
        return
    if order.status != new:
        order.status = new
        order.save(update_fields=["status"])


def _save_atb(request, item):
    AntibioticResult.objects.filter(item=item).delete()
    for i, name in enumerate(specs.ANTIBIOTICS):
        v = request.POST.get(f"atb_{i}", "")
        if v in SIR:
            AntibioticResult.objects.create(item=item, antibiotic=name, interpretation=v)
    for j in range(3):
        name = request.POST.get(f"atb_extra_name_{j}", "").strip()[:80]
        v = request.POST.get(f"atb_extra_val_{j}", "")
        if name and v in SIR and not AntibioticResult.objects.filter(item=item, antibiotic=name).exists():
            AntibioticResult.objects.create(item=item, antibiotic=name, interpretation=v)


def _atb_context(request, item):
    existing = {a.antibiotic: a.interpretation for a in item.antibiogramme.all()}
    posted = request.method == "POST"
    rows = []
    for i, name in enumerate(specs.ANTIBIOTICS):
        value = request.POST.get(f"atb_{i}", "") if posted else existing.get(name, "")
        rows.append({"i": i, "name": name, "value": value})
    extras_saved = [(n, v) for n, v in existing.items() if n not in specs.ANTIBIOTICS]
    extra = []
    for j in range(3):
        if posted:
            n, v = request.POST.get(f"atb_extra_name_{j}", ""), request.POST.get(f"atb_extra_val_{j}", "")
        else:
            n, v = extras_saved[j] if j < len(extras_saved) else ("", "")
        extra.append({"j": j, "name": n, "value": v})
    return rows, extra


def _flow(request, item, Model, Form, prepare=None, after=None):
    obj = Model.objects.filter(item=item).first()
    locked = bool(obj and obj.valide)
    if request.method != "POST":
        return None, Form(instance=obj), obj, locked
    action = request.POST.get("action", "save")
    back = redirect("result_entry", pk=item.pk)
    if action == "unlock":
        if obj and obj.valide and _override(request.user):
            obj.valide, obj.validated_by, obj.validated_at = False, None, None
            obj.save()
            _sync_status(item.order)
            messages.warning(request, "Résultats déverrouillés : ils sont de nouveau modifiables.")
        else:
            messages.error(request, "Action non autorisée.")
        return back, None, obj, locked
    if locked:
        messages.error(request, "Ces résultats sont validés : modification impossible.")
        return back, None, obj, locked
    form = Form(request.POST, instance=obj)
    if form.is_valid():
        with transaction.atomic():
            r = form.save(commit=False)
            r.item = item
            r.saved_by = request.user
            if prepare:
                prepare(r)
            if action == "validate":
                r.valide, r.validated_by, r.validated_at = True, request.user, timezone.now()
            r.save()
            if after:
                after(r)
            _sync_status(item.order)
        if action == "validate":
            messages.success(request, "Résultats validés et enregistrés dans le dossier du patient.")
            return redirect("patient_detail", pk=item.order.patient_id), form, r, False
        messages.success(request, "Résultats enregistrés (brouillon).")
        return back, form, r, False
    messages.error(request, "Corrigez les champs signalés en rouge.")
    return None, form, obj, locked


def _header(item):
    order, patient = item.order, item.order.patient
    days = _age_days(patient, order)
    return {"item": item, "order": order, "patient": patient, "exam": item.examination,
            "age_text": specs.age_label(days), "days": days}


def _sections(form, spec, nugent_title=None):
    out = []
    for title, fields in spec:
        out.append({"title": title, "nugent": title == nugent_title,
                    "fields": [{"bf": form[f], "unit": u, "ref": r} for f, u, r in fields]})
    return out


@module_required("analyses")
def result_entry(request, pk):
    item = get_object_or_404(OrderItem.objects.select_related(
        "order", "order__patient", "examination", "examination__category"), pk=pk)
    kind = specs.form_kind(item.examination)
    if kind is None:
        messages.info(request, "Cette analyse n'a pas encore de formulaire de résultats spécifique.")
        return redirect("patient_detail", pk=item.order.patient_id)
    if item.order.status == "ANNULE":
        messages.error(request, "Cette demande est annulée.")
        return redirect("patient_detail", pk=item.order.patient_id)
    return {"NFS": _nfs, "ECBU": _ecbu, "PV": _pv}[kind](request, item)


def _nfs(request, item):
    h = _header(item)
    sex = _sex(h["patient"])
    key = specs.ref_key(h["days"], sex)

    def prepare(r):
        r.age_days, r.sexe, r.ref_key = h["days"], sex, key
        specs.nfs_autocompute(r)

    def after(r):
        vals = [getattr(r, f) for f, _ in specs.NFS_FORMULE]
        if all(v is not None for v in vals) and not (97 <= sum(vals) <= 103):
            messages.warning(request, f"Attention : le total de la formule leucocytaire est de {sum(vals):.1f} % (attendu : 100 %).")

    resp, form, obj, locked = _flow(request, item, NfsResult, NfsForm, prepare, after)
    if resp:
        return resp
    if locked:
        for f in form.fields.values():
            f.disabled = True
    count_rows, formule_rows = specs.nfs_rows(form, key)
    ctx = dict(h, kind="NFS", form=form, obj=obj, locked=locked, count_rows=count_rows,
               formule_rows=formule_rows, group_label=specs.GROUP_LABEL[key],
               can_unlock=_override(request.user))
    return render(request, "resultats/nfs.html", ctx)


def _generic(request, item, kind, Model, Form, spec, prepare=None, nugent_title=None):
    h = _header(item)
    resp, form, obj, locked = _flow(request, item, Model, Form, prepare, lambda r: _save_atb(request, item))
    if resp:
        return resp
    if locked:
        for f in form.fields.values():
            f.disabled = True
    atb_rows, atb_extra = _atb_context(request, item)
    ctx = dict(h, kind=kind, form=form, obj=obj, locked=locked, sections=_sections(form, spec, nugent_title),
               atb_rows=atb_rows, atb_extra=atb_extra, can_unlock=_override(request.user))
    return render(request, "resultats/form.html", ctx)


def _ecbu(request, item):
    return _generic(request, item, "ECBU", EcbuResult, EcbuForm, specs.ECBU_SPEC)


def _pv(request, item):
    return _generic(request, item, "PV", PvResult, PvForm, specs.PV_SPEC,
                    prepare=specs.nugent_prepare, nugent_title="Coloration de Gram - score de Nugent")


@module_required("analyses", "patients")
def result_print(request, pk):
    item = get_object_or_404(OrderItem.objects.select_related(
        "order", "order__patient", "examination", "examination__category"), pk=pk)
    kind = specs.form_kind(item.examination)
    result = specs.get_result(item, kind) if kind else None
    if result is None:
        messages.error(request, "Aucun résultat enregistré pour cette analyse.")
        return redirect("patient_detail", pk=item.order.patient_id)
    h = _header(item)
    ctx = dict(h, kind=kind, result=result, sections=specs.build_sections(kind, result),
               atb=item.antibiogramme.all() if kind in ("ECBU", "PV") else [])
    if kind == "NFS":
        ctx["group_label"] = specs.GROUP_LABEL.get(result.ref_key, "")
    return render(request, "resultats/print.html", ctx)
