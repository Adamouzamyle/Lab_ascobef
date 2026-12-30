from django.conf import settings
from django.db import models, transaction
from django.utils import timezone


class PatientCounter(models.Model):
    year = models.PositiveIntegerField(unique=True)
    last_number = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.year} : {self.last_number}"


class Patient(models.Model):
    SEXE_CHOICES = [("M", "Masculin"), ("F", "Féminin")]
    GROUPE_CHOICES = [("", "Non connu")] + [
        (g, g) for g in ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
    ]

    numero = models.CharField("N° patient", max_length=20, unique=True, editable=False)
    nom = models.CharField("Nom", max_length=100)
    prenom = models.CharField("Prénom", max_length=100)
    sexe = models.CharField("Sexe", max_length=1, choices=SEXE_CHOICES)
    date_naissance = models.DateField("Date de naissance")
    telephone = models.CharField("Téléphone", max_length=30, blank=True)
    email = models.EmailField("Email", blank=True)
    adresse = models.CharField("Adresse", max_length=200, blank=True)
    profession = models.CharField("Profession", max_length=100, blank=True)
    groupe_sanguin = models.CharField("Groupe sanguin", max_length=3, choices=GROUPE_CHOICES, blank=True)
    allergies = models.TextField("Allergies", blank=True)
    antecedents = models.TextField("Antécédents médicaux", blank=True)
    contact_urgence = models.CharField("Personne à prévenir", max_length=200, blank=True)
    actif = models.BooleanField("Dossier actif", default=True)
    created_at = models.DateTimeField("Enregistré le", auto_now_add=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.PROTECT, related_name="patients_crees",
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.numero} - {self.nom} {self.prenom}"

    @property
    def age(self):
        today = timezone.localdate()
        d = self.date_naissance
        return today.year - d.year - ((today.month, today.day) < (d.month, d.day))

    def save(self, *args, **kwargs):
        if not self.numero:
            year = timezone.localdate().year
            with transaction.atomic():
                PatientCounter.objects.get_or_create(year=year)
                counter = PatientCounter.objects.select_for_update().get(year=year)
                counter.last_number += 1
                counter.save()
                self.numero = f"LAB-PAT-{year}-{counter.last_number:05d}"
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)