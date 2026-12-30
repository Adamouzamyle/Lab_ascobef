from decimal import Decimal

from django.conf import settings
from django.db import models, transaction
from django.db.models import Q, Sum
from django.utils import timezone

ZERO = Decimal("0")


def _sum(qs, field="amount"):
    return qs.aggregate(t=Sum(field))["t"] or ZERO


class Sequence(models.Model):
    key = models.CharField(max_length=30, unique=True)
    last_number = models.PositiveIntegerField(default=0)


def next_number(prefix):
    year = timezone.localdate().year
    key = f"{prefix}-{year}"
    with transaction.atomic():
        Sequence.objects.get_or_create(key=key)
        seq = Sequence.objects.select_for_update().get(key=key)
        seq.last_number += 1
        seq.save()
        return f"LAB-{prefix}-{year}-{seq.last_number:05d}"


class CashSession(models.Model):
    opened_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    opened_at = models.DateTimeField("Ouverte le", default=timezone.now)
    opening_amount = models.DecimalField("Fond de caisse", max_digits=12, decimal_places=0, default=0)
    closed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                  on_delete=models.PROTECT, related_name="+")
    closed_at = models.DateTimeField("Clôturée le", null=True, blank=True)
    expected_amount = models.DecimalField(max_digits=12, decimal_places=0, null=True, blank=True)
    counted_amount = models.DecimalField(max_digits=12, decimal_places=0, null=True, blank=True)
    difference = models.DecimalField(max_digits=12, decimal_places=0, null=True, blank=True)
    note = models.CharField("Remarque", max_length=250, blank=True)

    class Meta:
        ordering = ["-opened_at"]
        constraints = [
            models.UniqueConstraint(fields=["opened_by"], condition=Q(closed_at__isnull=True),
                                    name="une_caisse_ouverte_par_utilisateur"),
        ]

    def __str__(self):
        return f"Caisse {self.pk} - {self.opened_by}"

    @property
    def is_open(self):
        return self.closed_at is None

    def active_payments(self):
        return self.payments.filter(cancelled=False)

    @property
    def cash_in(self):
        return _sum(self.active_payments().filter(method="ESPECES"))

    @property
    def other_in(self):
        return _sum(self.active_payments().exclude(method="ESPECES"))

    @property
    def total_in(self):
        return _sum(self.active_payments())

    @property
    def expenses_total(self):
        return _sum(self.expenses.filter(cancelled=False))

    @property
    def expected_cash(self):
        return self.opening_amount + self.cash_in - self.expenses_total


class Invoice(models.Model):
    STATUS_CHOICES = [("EMISE", "Émise"), ("PARTIEL", "Partiellement payée"),
                      ("PAYEE", "Payée"), ("ANNULEE", "Annulée")]
    BADGES = {"EMISE": "secondary", "PARTIEL": "warning", "PAYEE": "success", "ANNULEE": "danger"}

    numero = models.CharField("N° facture", max_length=24, unique=True, editable=False)
    order = models.OneToOneField("analyses.AnalysisOrder", on_delete=models.PROTECT, related_name="facture")
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="factures")
    total = models.DecimalField("Total", max_digits=12, decimal_places=0)
    remise = models.DecimalField("Remise", max_digits=12, decimal_places=0, default=0)
    status = models.CharField("Statut", max_length=8, choices=STATUS_CHOICES, default="EMISE")
    created_at = models.DateTimeField("Émise le", auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="+")
    cancel_reason = models.CharField(max_length=250, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                     on_delete=models.PROTECT, related_name="+")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.numero

    @property
    def badge(self):
        return self.BADGES.get(self.status, "secondary")

    @property
    def net(self):
        return self.total - self.remise

    @property
    def paid(self):
        return _sum(self.payments.filter(cancelled=False))

    @property
    def reste(self):
        return self.net - self.paid

    def refresh_status(self):
        if self.status == "ANNULEE":
            return
        paid = self.paid
        if paid <= 0 and self.net > 0:
            new = "EMISE"
        elif paid >= self.net:
            new = "PAYEE"
        else:
            new = "PARTIEL"
        if new != self.status:
            self.status = new
            self.save(update_fields=["status"])

    def save(self, *args, **kwargs):
        if not self.numero:
            with transaction.atomic():
                self.numero = next_number("FAC")
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)


class Payment(models.Model):
    METHODS = [("ESPECES", "Espèces"), ("MOBILE", "Mobile money"),
               ("VIREMENT", "Virement"), ("CHEQUE", "Chèque")]

    numero = models.CharField("N° reçu", max_length=24, unique=True, editable=False)
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField("Montant", max_digits=12, decimal_places=0)
    method = models.CharField("Mode", max_length=10, choices=METHODS, default="ESPECES")
    reference = models.CharField("Référence", max_length=60, blank=True)
    session = models.ForeignKey(CashSession, on_delete=models.PROTECT, related_name="payments")
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField("Date", auto_now_add=True)
    cancelled = models.BooleanField(default=False)
    cancel_reason = models.CharField(max_length=250, blank=True)
    cancelled_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                     on_delete=models.PROTECT, related_name="+")
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.numero

    def save(self, *args, **kwargs):
        if not self.numero:
            with transaction.atomic():
                self.numero = next_number("REC")
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)


class Expense(models.Model):
    CATEGORIES = [("FOURNITURES", "Fournitures"), ("REACTIFS", "Réactifs et consommables"),
                  ("CHARGES", "Électricité, eau, loyer"), ("SALAIRES", "Salaires et primes"),
                  ("TRANSPORT", "Transport"), ("AUTRE", "Autre")]

    libelle = models.CharField("Libellé", max_length=150)
    categorie = models.CharField("Catégorie", max_length=12, choices=CATEGORIES, default="AUTRE")
    amount = models.DecimalField("Montant (KMF)", max_digits=12, decimal_places=0)
    session = models.ForeignKey(CashSession, on_delete=models.PROTECT, related_name="expenses")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField("Date", auto_now_add=True)
    cancelled = models.BooleanField(default=False)
    cancel_reason = models.CharField(max_length=250, blank=True)
    cancelled_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                     on_delete=models.PROTECT, related_name="+")
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
