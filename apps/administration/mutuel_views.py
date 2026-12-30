from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.decorators import module_required
from .models import Mutuelle, MutuelleRemise, ServiceType


@module_required("administration")
def mutuel_settings(request):
    values = {"societe": "", "service": "", "remise": ""}
    editing = False
    if request.method == "POST":
        societe = request.POST.get("societe", "").strip()[:150]
        service_id = request.POST.get("service", "")
        remise_raw = request.POST.get("remise", "").replace(",", ".").strip()
        values = {"societe": societe, "service": service_id, "remise": remise_raw}
        service = ServiceType.objects.filter(pk=int(service_id), actif=True).first() if service_id.isdigit() else None
        error = None
        remise = None
        try:
            remise = Decimal(remise_raw)
        except InvalidOperation:
            error = "La remise doit être un nombre."
        if error is None and not societe:
            error = "Saisissez le nom de la société."
        elif error is None and service is None:
            error = "Choisissez un examen médical."
        elif error is None and not (Decimal(0) <= remise <= Decimal(100)):
            error = "La remise doit être comprise entre 0 et 100 %."
        if error:
            messages.error(request, error)
        else:
            with transaction.atomic():
                mut = Mutuelle.objects.filter(nom__iexact=societe).first() or Mutuelle.objects.create(nom=societe)
                _, created = MutuelleRemise.objects.update_or_create(
                    mutuelle=mut, service=service, defaults={"remise": remise.quantize(Decimal("0.01"))})
            messages.success(request, ("Remise ajoutée : " if created else "Remise mise à jour : ")
                             + f"{mut.nom} - {service.nom} - {remise.quantize(Decimal('0.01'))} %")
            return redirect("mutuel_settings")
    else:
        edit = request.GET.get("edit", "")
        if edit.isdigit():
            r = MutuelleRemise.objects.select_related("mutuelle", "service").filter(pk=int(edit)).first()
            if r:
                editing = True
                values = {"societe": r.mutuelle.nom, "service": str(r.service_id), "remise": str(r.remise).rstrip("0").rstrip(".")}
    return render(request, "administration/mutuel.html", {
        "onglet": "mutuel", "values": values, "editing": editing,
        "services": ServiceType.objects.filter(actif=True),
        "mutuels": Mutuelle.objects.all(),
        "remises": MutuelleRemise.objects.select_related("mutuelle", "service"),
    })


@module_required("administration")
@require_POST
def mutuel_remise_delete(request, pk):
    r = get_object_or_404(MutuelleRemise.objects.select_related("mutuelle", "service"), pk=pk)
    label = f"{r.mutuelle.nom} - {r.service.nom}"
    r.delete()
    messages.warning(request, f"Ligne supprimée : {label}")
    return redirect("mutuel_settings")


@module_required("administration")
@require_POST
def service_type_create(request):
    nom = request.POST.get("nom", "").strip()[:100]
    if not nom:
        messages.error(request, "Saisissez le nom de l'examen médical.")
    elif ServiceType.objects.filter(nom__iexact=nom).exists():
        messages.warning(request, "Cet examen médical existe déjà.")
    else:
        ServiceType.objects.create(nom=nom)
        messages.success(request, f"Examen médical ajouté : {nom}")
    return redirect("mutuel_settings")
