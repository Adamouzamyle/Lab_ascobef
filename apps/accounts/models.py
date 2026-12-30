from django.contrib.auth.models import AbstractUser
from django.db import models


class Module(models.Model):
    code = models.SlugField("Code", unique=True)
    label = models.CharField("Nom", max_length=80)
    description = models.CharField("Description", max_length=200, blank=True)
    icon = models.CharField("Icône", max_length=40, default="bi-grid")
    url_name = models.CharField("Nom de l'URL", max_length=60)
    ordre = models.PositiveSmallIntegerField("Ordre", default=0)

    class Meta:
        ordering = ["ordre"]

    def __str__(self):
        return self.label


class Role(models.Model):
    name = models.CharField("Nom du rôle", max_length=80, unique=True)
    description = models.CharField("Description", max_length=200, blank=True)
    modules = models.ManyToManyField(Module, blank=True, verbose_name="Modules autorisés")
    can_validate = models.BooleanField("Peut valider les résultats", default=False)

    def __str__(self):
        return self.name


class User(AbstractUser):
    phone = models.CharField("Téléphone", max_length=30, blank=True)
    role = models.ForeignKey(Role, null=True, blank=True, on_delete=models.PROTECT)

    def allowed_modules(self):
        if self.is_superuser:
            return Module.objects.all()
        if self.role:
            return self.role.modules.all()
        return Module.objects.none()

    def can_access(self, code):
        return self.allowed_modules().filter(code=code).exists()

    @property
    def can_validate(self):
        return self.is_superuser or bool(self.role and self.role.can_validate)

from django.conf import settings


class LoginEvent(models.Model):
    EVENTS = [("LOGIN", "Connexion"), ("LOGOUT", "Déconnexion"), ("ECHEC", "Échec")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                             on_delete=models.SET_NULL, related_name="+")
    username = models.CharField("Identifiant", max_length=150, blank=True)
    event = models.CharField("Événement", max_length=6, choices=EVENTS)
    ip = models.GenericIPAddressField("Adresse IP", null=True, blank=True)
    created_at = models.DateTimeField("Date", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]