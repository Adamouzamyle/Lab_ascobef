from django.apps import apps
from django.db.models.signals import post_save

from .middleware import get_current_user

TRACKED = [
    "patients.Patient", "analyses.AnalysisOrder", "analyses.Examination",
    "caisse.Invoice", "caisse.Payment", "caisse.Expense", "caisse.CashSession",
    "personnel.Employee", "accounts.Role", "accounts.User", "administration.LabSettings",
]


def _log(sender, instance, created, update_fields=None, **kwargs):
    if sender._meta.label == "accounts.User" and update_fields and set(update_fields) <= {"last_login"}:
        return
    from .models import AuditLog
    user = get_current_user()
    AuditLog.objects.create(
        user_id=user.pk if user else None,
        username=user.get_username() if user else "",
        action="Création" if created else "Modification",
        model_name=str(sender._meta.verbose_name),
        object_id=str(instance.pk),
        object_repr=str(instance)[:200],
    )


def connect():
    for label in TRACKED:
        post_save.connect(_log, sender=apps.get_model(label), dispatch_uid="audit_" + label)
