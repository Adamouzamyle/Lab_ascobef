import platform
import shutil
from datetime import date, timedelta

import django
from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import connection
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.decorators import module_required
from apps.analyses.models import AnalysisOrder
from apps.caisse.models import Invoice
from apps.patients.models import Patient
from django.contrib.auth import get_user_model
from .backup import backup_dir, create_backup, list_backups
from .forms import LabSettingsForm
from .models import AuditLog, LabSettings

User = get_user_model()


def _backup_alert(backups):
    if not backups:
        return "Aucune sauvegarde n'existe encore."
    last = backups[0]["date"]
    if (timezone.now().replace(tzinfo=None) - last) > timedelta(hours=26):
        return f"La dernière sauvegarde date du {last:%d/%m/%Y à %H:%M} (plus de 24 h)."
    return ""


@module_required("administration")
def admin_home(request):
    backups = list_backups()
    return render(request, "administration/home.html", {
        "onglet": "accueil", "last_backup": backups[0] if backups else None,
        "alerte": _backup_alert(backups)})


@module_required("administration")
def lab_settings(request):
    obj = LabSettings.load()
    form = LabSettingsForm(request.POST or None, request.FILES or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Identité du laboratoire enregistrée.")
        return redirect("lab_settings")
    return render(request, "administration/lab_settings.html", {"onglet": "identite", "form": form, "obj": obj})


@module_required("administration")
def backup_list(request):
    backups = list_backups()
    return render(request, "administration/backup_list.html", {
        "onglet": "sauvegardes", "backups": backups, "alerte": _backup_alert(backups),
        "dossier": str(backup_dir())})


@module_required("administration")
@require_POST
def backup_create(request):
    ok, msg = create_backup()
    if ok:
        AuditLog.objects.create(user=request.user, username=request.user.get_username(),
                                action="Sauvegarde", model_name="Base de données", object_repr=msg)
        messages.success(request, f"Sauvegarde créée : {msg}")
    else:
        messages.error(request, f"Échec de la sauvegarde : {msg}")
    return redirect("backup_list")


@module_required("administration")
def backup_download(request, name):
    if name not in [b["name"] for b in list_backups()]:
        raise Http404
    AuditLog.objects.create(user=request.user, username=request.user.get_username(),
                            action="Téléchargement sauvegarde", model_name="Base de données", object_repr=name)
    return FileResponse(open(backup_dir() / name, "rb"), as_attachment=True, filename=name)


@module_required("administration")
def server_status(request):
    info = {}
    try:
        with connection.cursor() as c:
            c.execute("SELECT version()")
            info["pg_version"] = c.fetchone()[0]
            c.execute("SELECT pg_size_pretty(pg_database_size(current_database()))")
            info["db_size"] = c.fetchone()[0]
            c.execute("SELECT count(*) FROM pg_stat_activity WHERE datname = current_database()")
            info["connexions"] = c.fetchone()[0]
        info["db_ok"] = True
    except Exception as e:
        info["db_ok"] = False
        info["db_error"] = str(e)[:200]
    du = shutil.disk_usage(settings.BASE_DIR)
    info["disk_total"] = round(du.total / 1e9, 1)
    info["disk_free"] = round(du.free / 1e9, 1)
    info["disk_pct"] = round(100 * (du.total - du.free) / du.total)
    backups = list_backups()
    return render(request, "administration/server_status.html", {
        "onglet": "serveur", "info": info, "python": platform.python_version(),
        "django": django.get_version(), "os": platform.platform(),
        "now": timezone.localtime(), "debug": settings.DEBUG,
        "alerte": _backup_alert(backups), "last_backup": backups[0] if backups else None,
        "nb": {"patients": Patient.objects.count(), "demandes": AnalysisOrder.objects.count(),
               "factures": Invoice.objects.count(), "utilisateurs": User.objects.filter(is_active=True).count()},
    })


@module_required("administration")
def audit_log(request):
    q = request.GET.get("q", "").strip()
    du = request.GET.get("du", "")
    au = request.GET.get("au", "")
    qs = AuditLog.objects.all()
    if q:
        qs = qs.filter(username__icontains=q)
    try:
        if du:
            qs = qs.filter(created_at__date__gte=date.fromisoformat(du))
        if au:
            qs = qs.filter(created_at__date__lte=date.fromisoformat(au))
    except ValueError:
        pass
    page = Paginator(qs, 50).get_page(request.GET.get("page"))
    return render(request, "administration/audit_log.html", {
        "onglet": "journal", "page": page, "q": q, "du": du, "au": au})
