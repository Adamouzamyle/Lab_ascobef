from django.db.models import Prefetch

from .models import Mutuelle, MutuelleRemise, PatientMutuel


def coverage_context(patient=None, post=None):
    mutuels = Mutuelle.objects.prefetch_related(
        Prefetch("remises", queryset=MutuelleRemise.objects.select_related("service").order_by("service__nom"))
    ).order_by("nom")
    cov = None
    if patient is not None and patient.pk:
        cov = PatientMutuel.objects.filter(patient=patient).first()
    if post is not None:
        sel_m = post.get("mutuelle", "")
        sel_b = set(post.getlist("benefits"))
    else:
        sel_m = str(cov.mutuelle_id) if cov and cov.mutuelle_id else ""
        sel_b = {str(i) for i in cov.benefits.values_list("pk", flat=True)} if cov else set()
    return {"mutuels": mutuels, "sel_mutuel": sel_m, "sel_benefits": sel_b}


def save_coverage(patient, post):
    raw = post.get("mutuelle", "")
    mut = Mutuelle.objects.filter(pk=int(raw)).first() if raw.isdigit() else None
    cov = PatientMutuel.objects.filter(patient=patient).first()
    if cov is None:
        if mut is None:
            return
        cov = PatientMutuel.objects.create(patient=patient)
    cov.mutuelle = mut
    cov.save()
    if mut:
        ids = [int(x) for x in post.getlist("benefits") if x.isdigit()]
        cov.benefits.set(MutuelleRemise.objects.filter(pk__in=ids, mutuelle=mut))
    else:
        cov.benefits.clear()
