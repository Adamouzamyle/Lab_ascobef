from django.conf import settings
from django.db import models, transaction


class Service(models.Model):
    name = models.CharField("Service", max_length=100, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class EmployeeCounter(models.Model):
    last_number = models.PositiveIntegerField(default=0)


class Employee(models.Model):
    SEXE_CHOICES = [("M", "Masculin"), ("F", "Féminin")]

    matricule = models.CharField("Matricule", max_length=20, unique=True, editable=False)
    nom = models.CharField("Nom", max_length=100)
    prenom = models.CharField("Prénom", max_length=100)
    sexe = models.CharField("Sexe", max_length=1, choices=SEXE_CHOICES)
    date_naissance = models.DateField("Date de naissance", null=True, blank=True)
    telephone = models.CharField("Téléphone", max_length=30, blank=True)
    email = models.EmailField("Email", blank=True)
    adresse = models.CharField("Adresse", max_length=200, blank=True)
    fonction = models.CharField("Fonction", max_length=100)
    service = models.ForeignKey(Service, null=True, blank=True, on_delete=models.PROTECT,
                                related_name="employes", verbose_name="Service")
    date_embauche = models.DateField("Date d'embauche", null=True, blank=True)
    actif = models.BooleanField("Employé actif", default=True)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True,
                                on_delete=models.SET_NULL, related_name="employe")
    created_at = models.DateTimeField("Enregistré le", auto_now_add=True)

    class Meta:
        ordering = ["nom", "prenom"]

    def __str__(self):
        return f"{self.matricule} - {self.nom} {self.prenom}"

    def save(self, *args, **kwargs):
        if not self.matricule:
            with transaction.atomic():
                EmployeeCounter.objects.get_or_create(pk=1)
                counter = EmployeeCounter.objects.select_for_update().get(pk=1)
                counter.last_number += 1
                counter.save()
                self.matricule = f"LAB-EMP-{counter.last_number:05d}"
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)