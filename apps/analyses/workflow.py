from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.decorators import module_required
from .models import AnalysisOrder, AnalysisResult, Sample


def _flag(value, rmin, rmax):
    try:
        v = Decimal(value.replace(",", "."))
    except (InvalidOperation, AttributeError):
        return ""
    if not v.is_finite():
        return ""
    if rmin is not None and v < rmin:
        return "L"
    if rmax is not None and v > rmax:
        return "H"
    if rmin is not None or rmax is not None:
        return "N"
    return ""


def _results(order):
    return (AnalysisResult.objects.filter(item__order=order)
            .select_related("item__examination").order_by("ordre"))


@module_required("patients", "analyses", "caisse")
def order_detail(request, pk):
    order = get_object_or_404(AnalysisOrder.objects.select_related("patient"), pk=pk)
    return render(request, "analyses/order_detail.html", {
        "order": order,
        "results": _results(order),
        "peut_traiter": request.user.can_access("analyses"),
    })


@module_required("analyses")
@require_POST
def order_collect(request, pk):
    order = get_object_or_404(AnalysisOrder, pk=pk)
    if order.status != "DEMANDE":
        messages.error(request, "Cette demande n'est plus à l'étape du prélèvement.")
        return redirect("order_detail", pk=pk)
    with transaction.atomic():
        types = []
        for item in order.items.select_related("examination"):
            t = item.examination.sample_type
            if t not in types:
                types.append(t)
        for n, t in enumerate(types, 1):
            Sample.objects.create(order=order, sample_type=t,
                                  code=f"{order.numero}-{n}", collected_by=request.user)
        order.status = "PRELEVE"
        order.save(update_fields=["status"])
    messages.success(request, "Prélèvement enregistré.")
    return redirect("order_detail", pk=pk)


@module_required("analyses")
@require_POST
def order_start(request, pk):
    order = get_object_or_404(AnalysisOrder, pk=pk)
    if order.status != "PRELEVE":
        messages.error(request, "Le prélèvement doit d'abord être enregistré.")
        return redirect("order_detail", pk=pk)
    with transaction.atomic():
        ordre = 0
        for item in order.items.select_related("examination"):
            params = list(item.examination.parameters.all())
            if params:
                for p in params:
                    ordre += 1
                    AnalysisResult.objects.create(
                        item=item, parameter_name=p.name, unit=p.unit,
                        ref_min=p.ref_min, ref_max=p.ref_max, ref_text=p.ref_text, ordre=ordre)
            else:
                ordre += 1
                AnalysisResult.objects.create(item=item, parameter_name=item.examination.name, ordre=ordre)
        order.status = "EN_COURS"
        order.save(update_fields=["status"])
    messages.success(request, "Analyse démarrée. Vous pouvez saisir les résultats.")
    return redirect("order_results", pk=pk)


@module_required("analyses")
def order_results(request, pk):
    order = get_object_or_404(AnalysisOrder.objects.select_related("patient"), pk=pk)
    if order.status not in ("EN_COURS", "SAISI"):
        messages.error(request, "La saisie des résultats n'est pas disponible à cette étape.")
        return redirect("order_detail", pk=pk)
    results = list(_results(order))
    if request.method == "POST":
        with transaction.atomic():
            for r in results:
                r.value = request.POST.get(f"val_{r.pk}", "").strip()[:100]
                r.flag = _flag(r.value, r.ref_min, r.ref_max)
                r.entered_by = request.user
                r.entered_at = timezone.now()
                r.save()
            complete = all(r.value for r in results)
            order.status = "SAISI" if complete else "EN_COURS"
            order.save(update_fields=["status"])
        if complete:
            messages.success(request, "Résultats enregistrés. En attente de validation biologique.")
        else:
            messages.warning(request, "Résultats enregistrés, mais certains paramètres sont encore vides.")
        return redirect("order_detail", pk=pk)
    return render(request, "analyses/order_results.html", {"order": order, "results": results})


@module_required("analyses")
@require_POST
def order_validate(request, pk):
    if not request.user.can_validate:
        raise PermissionDenied
    order = get_object_or_404(AnalysisOrder, pk=pk)
    if order.status != "SAISI":
        messages.error(request, "Tous les résultats doivent être saisis avant la validation.")
        return redirect("order_detail", pk=pk)
    order.status = "VALIDE"
    order.validated_by = request.user
    order.validated_at = timezone.now()
    order.save(update_fields=["status", "validated_by", "validated_at"])
    messages.success(request, "Résultats validés.")
    return redirect("order_detail", pk=pk)


@module_required("analyses")
@require_POST
def order_reject(request, pk):
    if not request.user.can_validate:
        raise PermissionDenied
    order = get_object_or_404(AnalysisOrder, pk=pk)
    if order.status == "SAISI":
        order.status = "EN_COURS"
        order.save(update_fields=["status"])
        messages.warning(request, "Demande renvoyée en saisie.")
    return redirect("order_detail", pk=pk)


@module_required("analyses")
@require_POST
def order_cancel(request, pk):
    order = get_object_or_404(AnalysisOrder, pk=pk)
    motif = request.POST.get("motif", "").strip()
    if order.status in ("VALIDE", "ANNULE"):
        messages.error(request, "Cette demande ne peut plus être annulée.")
    elif not motif:
        messages.error(request, "Le motif d'annulation est obligatoire.")
    else:
        order.status = "ANNULE"
        order.cancel_reason = motif[:250]
        order.save(update_fields=["status", "cancel_reason"])
        messages.warning(request, "Demande annulée.")
    return redirect("order_detail", pk=pk)


@module_required("patients", "analyses")
def order_report(request, pk):
    order = get_object_or_404(AnalysisOrder.objects.select_related("patient", "validated_by"), pk=pk)
    if order.status != "VALIDE":
        messages.error(request, "Le compte rendu n'est disponible qu'après validation.")
        return redirect("order_detail", pk=pk)
    return render(request, "analyses/report.html", {
        "order": order,
        "results": _results(order),
        "sample": order.samples.order_by("collected_at").first(),
    })