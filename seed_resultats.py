from apps.analyses.models import ExamCategory, Examination

cat_h, _ = ExamCategory.objects.get_or_create(name="Hématologie")
cat_m, _ = ExamCategory.objects.get_or_create(name="Microbiologie")
ecbu = Examination.objects.filter(code="ECBU").first()
cat_pv = ecbu.category if ecbu else cat_m

Examination.objects.get_or_create(code="NFS", defaults=dict(
    name="Numération formule sanguine", category=cat_h, sample_type="Sang", price=3000))
Examination.objects.get_or_create(code="ECBU", defaults=dict(
    name="Examen cytobactériologique des urines", category=cat_m, sample_type="Urine", price=5000))
Examination.objects.get_or_create(code="PV", defaults=dict(
    name="Prélèvement vaginal (PV)", category=cat_pv, sample_type="Prélèvement vaginal", price=4000))
for code in ("NFS", "ECBU", "PV"):
    e = Examination.objects.get(code=code)
    print(code, "->", e.name, "|", e.category)
