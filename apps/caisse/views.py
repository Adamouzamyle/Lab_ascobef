from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.decorators import module_required
from apps.analyses.models import AnalysisOrder
from .forms import CloseForm, ExpenseForm, InvoiceForm, OpenForm, PaymentForm
from .models import CashSession, Expense, Invoice, Payment, ZERO, _sum


def _session(user):
    return CashSession.objects.filter(opened_by=user, closed_at__isnull=True).first()


def _override(user):
    return user.is_superuser or user.can_access("administration")


def _motif(request):
    return request.POST.get("motif", "").strip()[:250]


@module_required("caisse")
def caisse_home(request):
    today = timezone.localdate()
    pay_today = Payment.objects.filter(created_at__date=today, cancelled=False)
    exp_today = Expense.objects.filter(created_at__date=today, cancelled=False)
    impayees = list(Invoice.objects.exclude(status__in=["PAYEE", "ANNULEE"]))
    return render(request, "caisse/home.html", {
        "onglet": "accueil",
        "session": _session(request.user),
        "open_form": OpenForm(),
        "recettes": _sum(pay_today),
        "depenses": _sum(exp_today),
        "nb_impayees": len(impayees),
        "reste_total": sum((i.reste for i in impayees), ZERO),
        "a_facturer": AnalysisOrder.objects.filter(facture__isnull=True).exclude(status="ANNULE")
                      .select_related("patient").order_by("-created_at")[:10],
        "dernieres": Invoice.objects.select_related("patient")[:10],
    })


@module_required("caisse")
@require_POST
def session_open(request):
    form = OpenForm(request.POST)
    if _session(request.user):
        messages.error(request, "Vous avez déjà une caisse ouverte.")
    elif form.is_valid():
        CashSession.objects.create(opened_by=request.user, opening_amount=form.cleaned_data["opening_amount"])
        messages.success(request, "Caisse ouverte.")
    else:
        messages.error(request, "Fond de caisse invalide.")
    return redirect("caisse_index")


@module_required("caisse")
def session_close(request):
    session = _session(request.user)
    if not session:
        messages.error(request, "Aucune caisse ouverte.")
        return redirect("caisse_index")
    form = CloseForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            s = CashSession.objects.select_for_update().get(pk=session.pk)
            counted = form.cleaned_data["counted_amount"]
            s.expected_amount = s.expected_cash
            s.counted_amount = counted
            s.difference = counted - s.expected_amount
            s.closed_at = timezone.now()
            s.closed_by = request.user
            s.note = form.cleaned_data["note"]
            s.save()
        messages.success(request, "Caisse clôturée.")
        return redirect("session_detail", pk=session.pk)
    return render(request, "caisse/session_close.html", {"onglet": "sessions", "session": session, "form": form})


@module_required("caisse")
def session_list(request):
    qs = CashSession.objects.select_related("opened_by")
    page = Paginator(qs, 30).get_page(request.GET.get("page"))
    return render(request, "caisse/session_list.html", {"onglet": "sessions", "page": page})


@module_required("caisse")
def session_detail(request, pk):
    s = get_object_or_404(CashSession.objects.select_related("opened_by", "closed_by"), pk=pk)
    return render(request, "caisse/session_detail.html", {
        "onglet": "sessions", "s": s,
        "payments": s.payments.select_related("invoice", "received_by"),
        "expenses": s.expenses.select_related("created_by"),
    })


@module_required("caisse")
def invoice_list(request):
    q = request.GET.get("q", "").strip()
    statut = request.GET.get("statut", "")
    qs = Invoice.objects.select_related("patient")
    if q:
        qs = qs.filter(Q(numero__icontains=q) | Q(patient__nom__icontains=q)
                       | Q(patient__prenom__icontains=q) | Q(patient__numero__icontains=q))
    if statut:
        qs = qs.filter(status=statut)
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    return render(request, "caisse/invoice_list.html", {
        "onglet": "factures", "page": page, "q": q, "statut": statut, "statuts": Invoice.STATUS_CHOICES})


@module_required("caisse")
def invoice_create(request, order_pk):
    order = get_object_or_404(AnalysisOrder.objects.select_related("patient"), pk=order_pk)
    if hasattr(order, "facture"):
        return redirect("invoice_detail", pk=order.facture.pk)
    if order.status == "ANNULE":
        messages.error(request, "Cette demande est annulée.")
        return redirect("caisse_index")
    total = order.total
    form = InvoiceForm(request.POST or None, total=total)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            inv = Invoice(order=order, patient=order.patient, total=total,
                          remise=form.cleaned_data["remise"], created_by=request.user)
            inv.save()
            inv.refresh_status()
        messages.success(request, f"Facture créée : {inv.numero}")
        return redirect("invoice_detail", pk=inv.pk)
    return render(request, "caisse/invoice_form.html", {
        "onglet": "factures", "order": order, "total": total, "form": form})


@module_required("caisse")
def invoice_detail(request, pk):
    inv = get_object_or_404(Invoice.objects.select_related("patient", "order", "created_by"), pk=pk)
    session = _session(request.user)
    return render(request, "caisse/invoice_detail.html", {
        "onglet": "factures", "inv": inv, "session": session,
        "items": inv.order.items.select_related("examination"),
        "payments": inv.payments.select_related("received_by"),
        "pay_form": PaymentForm(),
        "nb_actifs": inv.payments.filter(cancelled=False).count(),
    })


@module_required("caisse")
@require_POST
def payment_create(request, pk):
    session = _session(request.user)
    if not session:
        messages.error(request, "Ouvrez d'abord votre caisse pour encaisser.")
        return redirect("invoice_detail", pk=pk)
    form = PaymentForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Montant ou mode de paiement invalide.")
        return redirect("invoice_detail", pk=pk)
    with transaction.atomic():
        inv = Invoice.objects.select_for_update().get(pk=pk)
        amount = Decimal(form.cleaned_data["amount"])
        if inv.status in ("ANNULEE", "PAYEE"):
            messages.error(request, "Cette facture n'accepte plus de paiement.")
        elif amount > inv.reste:
            messages.error(request, f"Le montant dépasse le reste à payer ({inv.reste:.0f} KMF).")
        else:
            p = Payment.objects.create(
                invoice=inv, amount=amount, method=form.cleaned_data["method"],
                reference=form.cleaned_data["reference"], session=session, received_by=request.user)
            inv.refresh_status()
            messages.success(request, f"Paiement enregistré : reçu {p.numero}")
    return redirect("invoice_detail", pk=pk)


@module_required("caisse")
@require_POST
def payment_cancel(request, pk):
    p = get_object_or_404(Payment.objects.select_related("invoice", "session"), pk=pk)
    motif = _motif(request)
    if p.cancelled:
        messages.error(request, "Ce paiement est déjà annulé.")
    elif not motif:
        messages.error(request, "Le motif d'annulation est obligatoire.")
    elif not p.session.is_open and not _override(request.user):
        messages.error(request, "La caisse de ce paiement est clôturée : seul un administrateur peut l'annuler.")
    else:
        with transaction.atomic():
            p.cancelled, p.cancel_reason = True, motif
            p.cancelled_by, p.cancelled_at = request.user, timezone.now()
            p.save(update_fields=["cancelled", "cancel_reason", "cancelled_by", "cancelled_at"])
            p.invoice.refresh_status()
        messages.warning(request, "Paiement annulé.")
    return redirect("invoice_detail", pk=p.invoice_id)


@module_required("caisse")
@require_POST
def invoice_cancel(request, pk):
    inv = get_object_or_404(Invoice, pk=pk)
    motif = _motif(request)
    if inv.status == "ANNULEE":
        messages.error(request, "Facture déjà annulée.")
    elif inv.payments.filter(cancelled=False).exists():
        messages.error(request, "Annulez d'abord les paiements de cette facture.")
    elif not motif:
        messages.error(request, "Le motif d'annulation est obligatoire.")
    else:
        inv.status, inv.cancel_reason = "ANNULEE", motif
        inv.cancelled_by, inv.cancelled_at = request.user, timezone.now()
        inv.save(update_fields=["status", "cancel_reason", "cancelled_by", "cancelled_at"])
        messages.warning(request, "Facture annulée.")
    return redirect("invoice_detail", pk=pk)


@module_required("caisse")
def invoice_print(request, pk):
    inv = get_object_or_404(Invoice.objects.select_related("patient", "order", "created_by"), pk=pk)
    return render(request, "caisse/invoice_print.html", {
        "inv": inv, "items": inv.order.items.select_related("examination"),
        "payments": inv.payments.filter(cancelled=False)})


@module_required("caisse")
def payment_receipt(request, pk):
    p = get_object_or_404(Payment.objects.select_related("invoice", "invoice__patient", "received_by"), pk=pk)
    return render(request, "caisse/receipt.html", {"p": p, "inv": p.invoice})


@module_required("caisse")
def expense_list(request):
    session = _session(request.user)
    form = ExpenseForm(request.POST or None)
    if request.method == "POST":
        if not session:
            messages.error(request, "Ouvrez d'abord votre caisse pour enregistrer une dépense.")
        elif form.is_valid():
            e = form.save(commit=False)
            e.session, e.created_by = session, request.user
            e.save()
            messages.success(request, "Dépense enregistrée.")
            return redirect("expense_list")
    page = Paginator(Expense.objects.select_related("created_by", "session"), 30).get_page(request.GET.get("page"))
    return render(request, "caisse/expense_list.html", {
        "onglet": "depenses", "form": form, "page": page, "session": session})


@module_required("caisse")
@require_POST
def expense_cancel(request, pk):
    e = get_object_or_404(Expense.objects.select_related("session"), pk=pk)
    motif = _motif(request)
    if e.cancelled:
        messages.error(request, "Dépense déjà annulée.")
    elif not motif:
        messages.error(request, "Le motif d'annulation est obligatoire.")
    elif not e.session.is_open and not _override(request.user):
        messages.error(request, "La caisse de cette dépense est clôturée : seul un administrateur peut l'annuler.")
    else:
        e.cancelled, e.cancel_reason = True, motif
        e.cancelled_by, e.cancelled_at = request.user, timezone.now()
        e.save(update_fields=["cancelled", "cancel_reason", "cancelled_by", "cancelled_at"])
        messages.warning(request, "Dépense annulée.")
    return redirect("expense_list")


def _parse(value, default):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return default


@module_required("caisse")
def report(request):
    today = timezone.localdate()
    d1 = _parse(request.GET.get("du"), today)
    d2 = _parse(request.GET.get("au"), today)
    pays = Payment.objects.filter(created_at__date__range=(d1, d2), cancelled=False)
    exps = Expense.objects.filter(created_at__date__range=(d1, d2), cancelled=False)
    labels = dict(Payment.METHODS)
    par_mode = [{"mode": labels.get(r["method"], r["method"]), "total": r["t"], "nb": r["n"]}
                for r in pays.values("method").annotate(t=Sum("amount"), n=models_count()).order_by("method")]
    par_user = [{"user": r["received_by__username"], "total": r["t"]}
                for r in pays.values("received_by__username").annotate(t=Sum("amount")).order_by("-t")]
    recettes, depenses = _sum(pays), _sum(exps)
    return render(request, "caisse/report.html", {
        "onglet": "rapports", "du": d1, "au": d2, "recettes": recettes, "depenses": depenses,
        "net": recettes - depenses, "par_mode": par_mode, "par_user": par_user,
        "nb_factures": Invoice.objects.filter(created_at__date__range=(d1, d2)).exclude(status="ANNULEE").count(),
    })


def models_count():
    from django.db.models import Count
    return Count("id")
