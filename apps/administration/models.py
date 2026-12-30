from django.core.validators import MaxValueValidator, MinValueValidator
from django.conf import settings
from django.db import models


class LabSettings(models.Model):
    nom = models.CharField("Nom du laboratoire", max_length=150, default="LABCOM")
    slogan = models.CharField("Slogan", max_length=200, blank=True, default="Laboratoire d'analyses médicales")
    adresse = models.CharField("Adresse", max_length=250, blank=True)
    telephone = models.CharField("Téléphone", max_length=60, blank=True)
    email = models.EmailField("Email", blank=True)
    logo = models.FileField("Logo (PNG ou JPG)", upload_to="logos/", blank=True)
    couleur = models.CharField("Couleur principale", max_length=7, default="#212529")
    devise = models.CharField("Devise", max_length=10, default="KMF")
    pied_document = models.TextField("Texte en bas des documents", blank=True)

    class Meta:
        verbose_name = "paramètres du laboratoire"
        verbose_name_plural = "paramètres du laboratoire"

    def __str__(self):
        return self.nom

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class AuditLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                             on_delete=models.SET_NULL, related_name="+")
    username = models.CharField("Utilisateur", max_length=150, blank=True)
    action = models.CharField("Action", max_length=40)
    model_name = models.CharField("Élément", max_length=80, blank=True)
    object_id = models.CharField(max_length=40, blank=True)
    object_repr = models.CharField("Détail", max_length=200, blank=True)
    created_at = models.DateTimeField("Date", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class ServiceType(models.Model):
    nom = models.CharField("Examen médical", max_length=100, unique=True)
    actif = models.BooleanField("Actif", default=True)

    class Meta:
        ordering = ["nom"]
        verbose_name = "type d'examen médical"
        verbose_name_plural = "types d'examens médicaux"

    def __str__(self):
        return self.nom


class Mutuelle(models.Model):
    nom = models.CharField("Société", max_length=150, unique=True)

    class Meta:
        ordering = ["nom"]
        verbose_name = "mutuel"
        verbose_name_plural = "mutuels"

    def __str__(self):
        return self.nom


class MutuelleRemise(models.Model):
    mutuelle = models.ForeignKey(Mutuelle, on_delete=models.CASCADE, related_name="remises")
    service = models.ForeignKey(ServiceType, on_delete=models.PROTECT, related_name="remises",
                                verbose_name="Examen médical")
    remise = models.DecimalField("Remise (%)", max_digits=5, decimal_places=2,
                                 validators=[MinValueValidator(0), MaxValueValidator(100)])

    class Meta:
        unique_together = ("mutuelle", "service")
        ordering = ["mutuelle__nom", "service__nom"]

    def __str__(self):
        return f"{self.mutuelle} - {self.service} ({self.remise} %)"


class PatientMutuel(models.Model):
    patient = models.OneToOneField("patients.Patient", on_delete=models.CASCADE, related_name="couverture")
    mutuelle = models.ForeignKey(Mutuelle, null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="patients")
    benefits = models.ManyToManyField(MutuelleRemise, blank=True, related_name="patients")

    def __str__(self):
        return f"{self.patient} - {self.mutuelle}"
