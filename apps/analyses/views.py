from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Prefetch, Q
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.decorators import module_required
from apps.patients.models import Patient
from .forms import ExaminationForm, OrderForm, ParameterFormSet
from .models import AnalysisOrder, ExamCategory, Examination, OrderItem


@module_required("analyses")
def order_list(request):
    q = request.GET.get("q", "").strip()
    statut = request.GET.get("statut", "")
    qs = AnalysisOrder.objects.select_related("patient")
    if q:
        qs = qs.filter(
            Q(numero__icontains=q) | Q(patient__nom__icontains=q)
            | Q(patient__prenom__icontains=q) | Q(patient__numero__icontains=q)
        )
    if statut:
        qs = qs.filter(status=statut)
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    return render(request, "analyses/order_list.html", {
        "page": page, "q": q, "statut": statut,
        "statuts": AnalysisOrder.STATUS_CHOICES,
    })


@module_required("patients", "analyses")
def order_create(request, patient_pk):
    patient = get_object_or_404(Patient, pk=patient_pk)
    form = OrderForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            order = AnalysisOrder(
                patient=patient,
                prescripteur=form.cleaned_data["prescripteur"],
                notes=form.cleaned_data["notes"],
                created_by=request.user,
            )
            order.save()
            OrderItem.objects.bulk_create([
                OrderItem(order=order, examination=e, price=e.price)
                for e in form.cleaned_data["examens"]
            ])
        messages.success(request, f"Demande enregistrée : {order.numero}")
        return redirect("order_detail", pk=order.pk)
    categories = ExamCategory.objects.prefetch_related(
        Prefetch("examinations", queryset=Examination.objects.filter(actif=True))
    )
    return render(request, "analyses/order_form.html", {
        "patient": patient, "form": form, "categories": categories,
        "selected": request.POST.getlist("examens"),
    })


@module_required("patients", "analyses", "caisse")
def order_detail(request, pk):
    order = get_object_or_404(AnalysisOrder.objects.select_related("patient"), pk=pk)
    return render(request, "analyses/order_detail.html", {"order": order})


@module_required("analyses")
def exam_catalogue(request):
    q = request.GET.get("q", "").strip()
    exams = Examination.objects.select_related("category")
    if q:
        exams = exams.filter(Q(name__icontains=q) | Q(code__icontains=q))
    return render(request, "analyses/catalogue.html", {"exams": exams, "q": q})


@module_required("analyses")
def exam_edit(request, pk=None):
    exam = get_object_or_404(Examination, pk=pk) if pk else Examination()
    form = ExaminationForm(request.POST or None, instance=exam)
    formset = ParameterFormSet(request.POST or None, instance=exam)
    if request.method == "POST" and form.is_valid() and formset.is_valid():
        with transaction.atomic():
            exam = form.save()
            formset.instance = exam
            formset.save()
        messages.success(request, "Examen enregistré.")
        return redirect("exam_catalogue")
    titre = f"Modifier {exam.code}" if pk else "Nouvel examen"
    return render(request, "analyses/exam_form.html",
                  {"form": form, "formset": formset, "titre": titre})