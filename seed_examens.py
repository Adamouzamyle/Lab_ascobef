from apps.analyses.models import ExamCategory, Examination, ExamParameter

exemples = [
    ("Hématologie", "NFS", "Numération formule sanguine", "Sang", 3000),
    ("Hématologie", "GS-RH", "Groupe sanguin et Rhésus", "Sang", 2500),
    ("Biochimie", "GLY", "Glycémie à jeun", "Sang", 1500),
    ("Biochimie", "CREA", "Créatinine", "Sang", 2000),
    ("Parasitologie", "GE", "Goutte épaisse (paludisme)", "Sang", 1500),
    ("Microbiologie", "ECBU", "Examen cytobactériologique des urines", "Urine", 5000),
]
for cat, code, nom, prel, prix in exemples:
    c, _ = ExamCategory.objects.get_or_create(name=cat)
    e, _ = Examination.objects.get_or_create(
        code=code, defaults=dict(name=nom, category=c, sample_type=prel, price=prix))

gly = Examination.objects.get(code="GLY")
if not gly.parameters.exists():
    ExamParameter.objects.create(examination=gly, name="Glycémie", unit="g/L", ref_min="0.70", ref_max="1.10")
print("Examens :", Examination.objects.count())