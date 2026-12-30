from decimal import Decimal

NFS_COUNT = [
    ("gb", "Leucocytes (GB)", "G/L"), ("gr", "Hématies (GR)", "T/L"), ("hb", "Hémoglobine (Hb)", "g/dL"),
    ("ht", "Hématocrite (Ht)", "%"), ("vgm", "VGM", "fL"), ("tcmh", "TCMH", "pg"),
    ("ccmh", "CCMH", "g/dL"), ("plaq", "Plaquettes", "G/L"),
]
NFS_FORMULE = [
    ("pnn", "Polynucléaires neutrophiles"), ("pne", "Polynucléaires éosinophiles"),
    ("pnb", "Polynucléaires basophiles"), ("lym", "Lymphocytes"), ("mono", "Monocytes"),
]

_F_NN = dict(pnn=(45, 75), pne=(1, 6), pnb=(0, 1), lym=(20, 40), mono=(5, 15))
_F_ENF = dict(pnn=(30, 60), pne=(1, 5), pnb=(0, 1), lym=(35, 65), mono=(2, 10))
_F_ADU = dict(pnn=(40, 75), pne=(1, 5), pnb=(0, 1), lym=(20, 45), mono=(2, 10))

# Valeurs indicatives : a faire valider/ajuster par le biologiste responsable.
NFS_REF = {
    "NN": dict(gb=(10, 25), gr=(5.0, 6.0), hb=(14, 20), ht=(44, 60), vgm=(95, 120), tcmh=(30, 37),
               ccmh=(30, 36), plaq=(140, 440), **_F_NN),
    "ENF": dict(gb=(4, 12), gr=(3.6, 5.0), hb=(11, 15.5), ht=(34, 44), vgm=(72, 88), tcmh=(24, 30),
                ccmh=(32, 36), plaq=(140, 440), **_F_ENF),
    "ADO_M": dict(gb=(4.5, 13), gr=(4.2, 5.6), hb=(13, 16), ht=(38, 50), vgm=(80, 100), tcmh=(27, 32),
                  ccmh=(32, 36), plaq=(140, 440), **_F_ADU),
    "ADO_F": dict(gb=(4.5, 13), gr=(4.0, 5.2), hb=(12, 16), ht=(36, 46), vgm=(80, 100), tcmh=(27, 32),
                  ccmh=(32, 36), plaq=(140, 440), **_F_ADU),
    "ADU_M": dict(gb=(4, 10), gr=(4.5, 5.9), hb=(13, 17), ht=(40, 54), vgm=(80, 100), tcmh=(27, 32),
                  ccmh=(32, 36), plaq=(150, 400), **_F_ADU),
    "ADU_F": dict(gb=(4, 10), gr=(4.0, 5.2), hb=(12, 16), ht=(36, 46), vgm=(80, 100), tcmh=(27, 32),
                  ccmh=(32, 36), plaq=(150, 400), **_F_ADU),
}
GROUP_LABEL = {
    "NN": "Nouveau-né (moins de 1 mois)",
    "ENF": "Enfant (1 mois à 11 ans)",
    "ADO_M": "Adolescent garçon (12 à 17 ans)",
    "ADO_F": "Adolescente (12 à 17 ans)",
    "ADU_M": "Homme adulte (18 ans et plus)",
    "ADU_F": "Femme adulte (18 ans et plus)",
}

ANTIBIOTICS = [
    "Amoxicilline", "Amoxicilline + acide clavulanique", "Céfixime", "Ceftriaxone", "Ciprofloxacine",
    "Cotrimoxazole", "Gentamicine", "Amikacine", "Nitrofurantoïne", "Fosfomycine",
    "Acide nalidixique", "Imipénème",
]

ECBU_SPEC = [
    ("Examen macroscopique", [("aspect", "", ""), ("couleur", "", "")]),
    ("Examen chimique (bandelette urinaire)", [
        ("ph", "", "5 - 8"), ("densite", "", "1,005 - 1,030"), ("leuco_bandelette", "", "Négatif"),
        ("nitrites", "", "Négatif"), ("proteines", "", "Négatif"), ("glucose", "", "Négatif"),
        ("sang_bandelette", "", "Négatif"), ("cetones", "", "Négatif")]),
    ("Examen cytologique", [
        ("leucocytes", "/mm³", "< 10"), ("hematies", "/mm³", "< 10"),
        ("cellules_epitheliales", "", "Absentes à rares"), ("cylindres", "", "Absents"),
        ("cristaux", "", "Absents"), ("levures", "", "Absentes"), ("parasites", "", "Absents")]),
    ("Examen bactériologique", [
        ("gram", "", ""), ("culture", "", ""), ("germe", "", ""), ("numeration", "", "")]),
]
PV_SPEC = [
    ("Examen macroscopique", [
        ("aspect_pertes", "", ""), ("odeur", "", "Normale"), ("ph_vaginal", "", "3,8 - 4,5"),
        ("test_amines", "", "Négatif")]),
    ("Examen direct à l'état frais", [
        ("leucocytes", "", ""), ("hematies", "", ""), ("cellules_epitheliales", "", ""),
        ("trichomonas", "", "Absent"), ("levures", "", "Absents"), ("clue_cells", "", "Absentes")]),
    ("Coloration de Gram - score de Nugent", [
        ("nugent_lacto", "", ""), ("nugent_gardnerella", "", ""), ("nugent_mobiluncus", "", ""),
        ("diplocoques", "", "Absents")]),
    ("Culture", [("culture", "", ""), ("germes", "", "")]),
]


def form_kind(exam):
    code = (exam.code or "").strip().upper()
    if code in ("NFS", "ECBU", "PV"):
        return code
    n = (exam.name or "").lower()
    if n.startswith("nfs") or "formule sanguine" in n or "hémogramme" in n or "hemogramme" in n:
        return "NFS"
    if "ecbu" in n or "cytobactériologique des urines" in n or "cytobacteriologique des urines" in n:
        return "ECBU"
    if n.startswith("pv") or "prélèvement vaginal" in n or "prelevement vaginal" in n:
        return "PV"
    return None


def get_result(item, kind):
    from .models import EcbuResult, NfsResult, PvResult
    model = {"NFS": NfsResult, "ECBU": EcbuResult, "PV": PvResult}[kind]
    return model.objects.filter(item=item).first()


def ref_key(age_days, sex):
    if age_days < 30:
        return "NN"
    if age_days < 4383:
        return "ENF"
    return ("ADO_" if age_days < 6574 else "ADU_") + ("F" if sex == "F" else "M")


def age_label(days):
    if days < 30:
        return f"{days} jour(s)"
    if days < 730:
        return f"{days // 30} mois"
    return f"{int(days / 365.25)} ans"


def _g(x):
    return f"{x:g}".replace(".", ",")


def ref_text(rng):
    return f"{_g(rng[0])} - {_g(rng[1])}"


def num(v):
    if v is None:
        return ""
    return format(Decimal(v).normalize(), "f").replace(".", ",")


def flag(v, rng):
    if v is None or rng is None:
        return ""
    v = float(v)
    if v < rng[0]:
        return "B"
    if v > rng[1]:
        return "H"
    return ""


def nfs_autocompute(r):
    zero = Decimal(0)
    if r.vgm is None and r.ht and r.gr and r.gr != zero:
        r.vgm = (r.ht * 10 / r.gr).quantize(Decimal("0.1"))
    if r.tcmh is None and r.hb and r.gr and r.gr != zero:
        r.tcmh = (r.hb * 10 / r.gr).quantize(Decimal("0.1"))
    if r.ccmh is None and r.hb and r.ht and r.ht != zero:
        r.ccmh = (r.hb * 100 / r.ht).quantize(Decimal("0.1"))


def nfs_rows(form, key):
    ref = NFS_REF[key]

    def mk(f, label, unit):
        form.fields[f].widget.attrs.update({"data-min": ref[f][0], "data-max": ref[f][1]})
        return {"name": f, "label": label, "unit": unit, "ref": ref_text(ref[f]), "field": form[f]}

    return [mk(f, l, u) for f, l, u in NFS_COUNT], [mk(f, l, "%") for f, l in NFS_FORMULE]


def nugent_label(score):
    if score is None:
        return ""
    if score <= 3:
        return "Flore normale"
    if score <= 6:
        return "Flore intermédiaire"
    return "Vaginose bactérienne"


def nugent_prepare(r):
    parts = [r.nugent_lacto, r.nugent_gardnerella, r.nugent_mobiluncus]
    r.nugent_score = sum(p for p in parts if p is not None) if any(p is not None for p in parts) else None


def build_sections(kind, r):
    if kind == "NFS":
        ref = NFS_REF[r.ref_key] if r.ref_key in NFS_REF else NFS_REF["ADU_M"]
        rows = []
        for f, label, unit in NFS_COUNT:
            v = getattr(r, f)
            if v is not None:
                rows.append({"label": label, "value": num(v), "unit": unit,
                             "ref": ref_text(ref[f]), "flag": flag(v, ref[f])})
        rows2 = []
        for f, label in NFS_FORMULE:
            v = getattr(r, f)
            if v is not None:
                absval = (r.gb * v / 100).quantize(Decimal("0.01")) if r.gb is not None else None
                rows2.append({"label": label, "value": num(v), "unit": "%", "ref": ref_text(ref[f]),
                              "flag": flag(v, ref[f]), "abs": num(absval) if absval is not None else ""})
        out = []
        if rows:
            out.append({"title": "Numération globulaire", "rows": rows, "show_abs": False})
        if rows2:
            out.append({"title": "Formule leucocytaire", "rows": rows2, "show_abs": True})
        return out
    spec = ECBU_SPEC if kind == "ECBU" else PV_SPEC
    out = []
    for title, fields in spec:
        rows = []
        for f, unit, ref in fields:
            v = getattr(r, f)
            if v in (None, ""):
                continue
            disp = getattr(r, f"get_{f}_display", None)
            if disp is not None:
                value = disp()
            elif isinstance(v, Decimal):
                value = num(v)
            else:
                value = str(v)
            fl = ""
            if kind == "ECBU" and f in ("leucocytes", "hematies") and v >= 10:
                fl = "H"
            rows.append({"label": r._meta.get_field(f).verbose_name, "value": value,
                         "unit": unit, "ref": ref, "flag": fl})
        if kind == "PV" and title.startswith("Coloration") and r.nugent_score is not None:
            rows.append({"label": "Score de Nugent", "value": f"{r.nugent_score} / 10 - {nugent_label(r.nugent_score)}",
                         "unit": "", "ref": "0 - 3 : flore normale", "flag": "H" if r.nugent_score >= 7 else ""})
        if rows:
            out.append({"title": title, "rows": rows, "show_abs": False})
    return out
