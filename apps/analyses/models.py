from django.conf import settings
from django.db import models, transaction
from django.utils import timezone


class ExamCategory(models.Model):
    name = models.CharField("Catégorie", max_length=100, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "catégorie d'examens"
        verbose_name_plural = "catégories d'examens"

    def __str__(self):
        return self.name


class Examination(models.Model):
    code = models.CharField("Code", max_length=20, unique=True)
    name = models.CharField("Nom de l'examen", max_length=150)
    category = models.ForeignKey(ExamCategory, on_delete=models.PROTECT,
                                 related_name="examinations", verbose_name="Catégorie")
    sample_type = models.CharField("Type de prélèvement", max_length=60, default="Sang")
    price = models.DecimalField("Tarif (KMF)", max_digits=12, decimal_places=0, default=0)
    actif = models.BooleanField("Disponible", default=True)

    class Meta:
        ordering = ["category__name", "name"]

    def __str__(self):
        return f"{self.code} - {self.name}"


class ExamParameter(models.Model):
    examination = models.ForeignKey(Examination, on_delete=models.CASCADE, related_name="parameters")
    name = models.CharField("Paramètre", max_length=100)
    unit = models.CharField("Unité", max_length=30, blank=True)
    ref_min = models.DecimalField("Valeur min", max_digits=10, decimal_places=3, null=True, blank=True)
    ref_max = models.DecimalField("Valeur max", max_digits=10, decimal_places=3, null=True, blank=True)
    ref_text = models.CharField("Référence (texte)", max_length=100, blank=True)

    def __str__(self):
        return f"{self.examination.code} / {self.name}"


class OrderCounter(models.Model):
    year = models.PositiveIntegerField(unique=True)
    last_number = models.PositiveIntegerField(default=0)


class AnalysisOrder(models.Model):
    STATUS_CHOICES = [
        ("DEMANDE", "Demande enregistrée"),
        ("PRELEVE", "Prélèvement effectué"),
        ("EN_COURS", "En cours d'analyse"),
        ("SAISI", "Résultats saisis"),
        ("VALIDE", "Validée"),
        ("ANNULE", "Annulée"),
    ]
    BADGES = {"DEMANDE": "secondary", "PRELEVE": "info", "EN_COURS": "warning",
              "SAISI": "primary", "VALIDE": "success", "ANNULE": "danger"}

    numero = models.CharField("N° demande", max_length=20, unique=True, editable=False)
    patient = models.ForeignKey("patients.Patient", on_delete=models.PROTECT, related_name="demandes")
    prescripteur = models.CharField("Médecin prescripteur", max_length=150, blank=True)
    notes = models.TextField("Remarques", blank=True)
    status = models.CharField("Statut", max_length=10, choices=STATUS_CHOICES, default="DEMANDE")
    validated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                     on_delete=models.PROTECT, related_name="demandes_validees")
    validated_at = models.DateTimeField(null=True, blank=True)
    cancel_reason = models.CharField("Motif d'annulation", max_length=250, blank=True)
    created_at = models.DateTimeField("Créée le", auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                   on_delete=models.PROTECT, related_name="demandes_creees")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.numero

    @property
    def badge(self):
        return self.BADGES.get(self.status, "secondary")

    @property
    def total(self):
        return sum(i.price for i in self.items.all())

    def save(self, *args, **kwargs):
        if not self.numero:
            year = timezone.localdate().year
            with transaction.atomic():
                OrderCounter.objects.get_or_create(year=year)
                counter = OrderCounter.objects.select_for_update().get(year=year)
                counter.last_number += 1
                counter.save()
                self.numero = f"LAB-ORD-{year}-{counter.last_number:05d}"
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)


class OrderItem(models.Model):
    order = models.ForeignKey(AnalysisOrder, on_delete=models.CASCADE, related_name="items")
    examination = models.ForeignKey(Examination, on_delete=models.PROTECT)
    price = models.DecimalField("Tarif appliqué", max_digits=12, decimal_places=0)

    class Meta:
        unique_together = ("order", "examination")

class Sample(models.Model):
    order = models.ForeignKey(AnalysisOrder, on_delete=models.CASCADE, related_name="samples")
    code = models.CharField("Code échantillon", max_length=30, unique=True)
    sample_type = models.CharField("Type", max_length=60)
    collected_at = models.DateTimeField("Prélevé le", default=timezone.now)
    collected_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                     on_delete=models.PROTECT, related_name="+")

    def __str__(self):
        return self.code


class AnalysisResult(models.Model):
    item = models.ForeignKey(OrderItem, on_delete=models.CASCADE, related_name="results")
    parameter_name = models.CharField("Paramètre", max_length=150)
    unit = models.CharField("Unité", max_length=30, blank=True)
    ref_min = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True)
    ref_max = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True)
    ref_text = models.CharField(max_length=100, blank=True)
    value = models.CharField("Résultat", max_length=100, blank=True)
    flag = models.CharField(max_length=1, blank=True)
    ordre = models.PositiveIntegerField(default=0)
    entered_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                   on_delete=models.PROTECT, related_name="+")
    entered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["ordre"]

    @property
    def reference(self):
        if self.ref_min is not None and self.ref_max is not None:
            return f"{self.ref_min:g} - {self.ref_max:g}"
        if self.ref_min is not None:
            return f">= {self.ref_min:g}"
        if self.ref_max is not None:
            return f"<= {self.ref_max:g}"
        return self.ref_text