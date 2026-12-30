from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Prefetch, ProtectedError, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.decorators import module_required
from apps.analyses.models import AnalysisOrder, ExamCategory, Examination, OrderItem
from apps.administration.mutuel import coverage_context, save_coverage
from apps.administration.models import PatientMutuel
from apps.resultats import specs
from .forms import PatientForm
from .models import Patient


@module_required("patients")
def patient_list(request):
    q = request.GET.get("q", "").strip()
    qs = Patient.objects.all()
    if q:
        qs = qs.filter(
            Q(nom__icontains=q) | Q(prenom__icontains=q)
            | Q(numero__icontains=q) | Q(telephone__icontains=q)
        )
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    return render(request, "patients/patient_list.html", {"page": page, "q": q})


@module_required("patients")
def patient_create(request):
    form = PatientForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        patient = form.save(commit=False)
        patient.created_by = request.user
        patient.save()
        save_coverage(patient, request.POST)
        messages.success(request, f"Patient enregistré : {patient.numero}")
        return redirect("patient_detail", pk=patient.pk)
    ctx = coverage_context(None, request.POST if request.method == "POST" else None)
    return render(request, "patients/patient_form.html", dict(ctx, form=form, titre="Nouveau patient"))


@module_required("patients")
def patient_detail(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    categories = ExamCategory.objects.prefetch_related(
        Prefetch("examinations", queryset=Examination.objects.filter(actif=True).order_by("name"))
    )
    items = (OrderItem.objects.filter(order__patient=patient)
             .select_related("order", "examination", "examination__category")
             .order_by("-order__created_at", "-id"))
    rows = []
    for it in items:
        o = it.order
        kind = specs.form_kind(it.examination)
        res = specs.get_result(it, kind) if kind else None
        rows.append({"item": it, "kind": kind, "result": res,
                     "removable": o.status == "DEMANDE" and not hasattr(o, "facture") and res is None})
    return render(request, "patients/patient_detail.html", {
        "patient": patient, "categories": categories, "rows": rows,
        "can_enter": request.user.can_access("analyses"),
        "coverage": PatientMutuel.objects.filter(patient=patient).select_related("mutuelle")
                    .prefetch_related("benefits__service").first()})


@module_required("patients")
def patient_update(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    form = PatientForm(request.POST or None, instance=patient)
    if request.method == "POST" and form.is_valid():
        form.save()
        save_coverage(patient, request.POST)
        messages.success(request, "Dossier mis à jour.")
        return redirect("patient_detail", pk=patient.pk)
    ctx = coverage_context(patient, request.POST if request.method == "POST" else None)
    return render(request, "patients/patient_form.html",
                  dict(ctx, form=form, titre=f"Modifier {patient.numero}"))


@module_required("patients", "analyses")
@require_POST
def patient_add_analysis(request, pk):
    patient = get_object_or_404(Patient, pk=pk)
    try:
        exam = Examination.objects.get(pk=int(request.POST.get("examination", "")), actif=True)
    except (ValueError, Examination.DoesNotExist):
        messages.error(request, "Veuillez choisir une analyse dans la liste.")
        return redirect("patient_detail", pk=pk)
    today = timezone.localdate()
    with transaction.atomic():
        candidates = list(AnalysisOrder.objects.select_for_update().filter(
            patient=patient, status="DEMANDE", created_at__date=today).order_by("-created_at")[:5])
        order = next((o for o in candidates if not hasattr(o, "facture")), None)
        if order is None:
            order = AnalysisOrder(patient=patient, created_by=request.user)
            order.save()
        if order.items.filter(examination=exam).exists():
            messages.warning(request, f"« {exam.name} » figure déjà dans la demande {order.numero}.")
        else:
            OrderItem.objects.create(order=order, examination=exam, price=exam.price)
            messages.success(request, f"« {exam.name} » ajoutée à la demande {order.numero}.")
    return redirect("patient_detail", pk=pk)


@module_required("patients", "analyses")
@require_POST
def patient_remove_analysis(request, pk):
    item = get_object_or_404(OrderItem.objects.select_related("order", "examination"), pk=pk)
    order = item.order
    patient_pk = order.patient_id
    if order.status != "DEMANDE" or hasattr(order, "facture"):
        messages.error(request, "Cette analyse ne peut plus être retirée (prélèvement fait ou facture émise).")
    else:
        try:
            with transaction.atomic():
                name = item.examination.name
                item.delete()
                if not order.items.exists():
                    order.status = "ANNULE"
                    order.save(update_fields=["status"])
            messages.warning(request, f"« {name} » retirée de la demande.")
        except ProtectedError:
            messages.error(request, "Des résultats sont déjà enregistrés pour cette analyse.")
    return redirect("patient_detail", pk=patient_pk)
