from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


def ch(*values):
    return [(v, v) for v in values]


def dec(label, digits=8, places=2):
    return models.DecimalField(label, max_digits=digits, decimal_places=places, null=True, blank=True,
                               validators=[MinValueValidator(0)])


def sel(label, choices, length=60):
    return models.CharField(label, max_length=length, choices=choices, blank=True)


NEG = ch("Négatif", "Traces", "+", "++", "+++")

LACTO = [(0, "0 - Plus de 30 par champ"), (1, "1 - 5 à 30"), (2, "2 - 1 à 4"),
         (3, "3 - Moins de 1"), (4, "4 - Absents")]
GARDN = [(0, "0 - Absents"), (1, "1 - Moins de 1"), (2, "2 - 1 à 4"),
         (3, "3 - 5 à 30"), (4, "4 - Plus de 30")]
MOBIL = [(0, "0 - Absents"), (1, "1 - Moins de 5 par champ"), (2, "2 - 5 ou plus par champ")]


class ResultBase(models.Model):
    item = models.OneToOneField("analyses.OrderItem", on_delete=models.PROTECT, related_name="%(class)s")
    commentaire = models.TextField("Commentaire / conclusion", blank=True)
    valide = models.BooleanField("Validé", default=False)
    saved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                 on_delete=models.PROTECT, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    saved_at = models.DateTimeField(auto_now=True)
    validated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                     on_delete=models.PROTECT, related_name="+")
    validated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True


class NfsResult(ResultBase):
    gb = dec("Leucocytes (GB)")
    gr = dec("Hématies (GR)")
    hb = dec("Hémoglobine (Hb)")
    ht = dec("Hématocrite (Ht)")
    vgm = dec("VGM")
    tcmh = dec("TCMH")
    ccmh = dec("CCMH")
    plaq = dec("Plaquettes")
    pnn = dec("Polynucléaires neutrophiles")
    pne = dec("Polynucléaires éosinophiles")
    pnb = dec("Polynucléaires basophiles")
    lym = dec("Lymphocytes")
    mono = dec("Monocytes")
    age_days = models.IntegerField(null=True, blank=True)
    sexe = models.CharField(max_length=1, blank=True)
    ref_key = models.CharField(max_length=8, blank=True)

    class Meta:
        verbose_name = "résultat NFS"
        verbose_name_plural = "résultats NFS"


class EcbuResult(ResultBase):
    aspect = sel("Aspect", ch("Limpide", "Légèrement trouble", "Trouble", "Hématique", "Purulent"))
    couleur = sel("Couleur", ch("Jaune pâle", "Jaune", "Jaune foncé", "Orangé", "Rougeâtre", "Brunâtre"))
    ph = dec("pH", 4, 1)
    densite = dec("Densité", 5, 3)
    leuco_bandelette = sel("Leucocytes (bandelette)", NEG)
    nitrites = sel("Nitrites", ch("Négatif", "Positif"))
    proteines = sel("Protéines", NEG)
    glucose = sel("Glucose", NEG)
    sang_bandelette = sel("Sang (bandelette)", NEG)
    cetones = sel("Corps cétoniques", NEG)
    leucocytes = models.PositiveIntegerField("Leucocytes (/mm³)", null=True, blank=True)
    hematies = models.PositiveIntegerField("Hématies (/mm³)", null=True, blank=True)
    cellules_epitheliales = sel("Cellules épithéliales", ch("Absentes", "Rares", "Quelques", "Nombreuses"))
    cylindres = sel("Cylindres", ch("Absents", "Présents"))
    cristaux = sel("Cristaux", ch("Absents", "Présents"))
    levures = sel("Levures", ch("Absentes", "Présentes"))
    parasites = models.CharField("Parasites (ex. œufs de Schistosoma)", max_length=150, blank=True)
    gram = sel("Examen direct après coloration de Gram",
               ch("Absence de germe", "Bacilles Gram négatif", "Cocci Gram positif",
                  "Bacilles Gram positif", "Cocci Gram négatif", "Flore mixte"))
    culture = sel("Résultat de la culture",
                  ch("Négative (stérile)", "Positive", "Contaminée (flore polymicrobienne)"))
    germe = models.CharField("Germe identifié", max_length=150, blank=True)
    numeration = sel("Numération bactérienne",
                     ch("< 10³ UFC/mL", "10³ à 10⁴ UFC/mL", "10⁴ à 10⁵ UFC/mL", "≥ 10⁵ UFC/mL"))

    class Meta:
        verbose_name = "résultat ECBU"
        verbose_name_plural = "résultats ECBU"


class PvResult(ResultBase):
    aspect_pertes = sel("Aspect des pertes",
                        ch("Absentes", "Blanchâtres", "Jaunâtres", "Verdâtres", "Grisâtres",
                           "Sanguinolentes", "Épaisses (lait caillé)"))
    odeur = sel("Odeur", ch("Normale", "Fétide (odeur de poisson)"))
    ph_vaginal = dec("pH vaginal", 3, 1)
    test_amines = sel("Test à la potasse (amines)", ch("Négatif", "Positif"))
    leucocytes = sel("Leucocytes", ch("Absents", "Rares", "Quelques", "Nombreux", "Très nombreux"))
    hematies = sel("Hématies", ch("Absentes", "Rares", "Quelques", "Nombreuses"))
    cellules_epitheliales = sel("Cellules épithéliales", ch("Rares", "Quelques", "Nombreuses"))
    trichomonas = sel("Trichomonas vaginalis", ch("Absent", "Présent"))
    levures = sel("Levures / filaments mycéliens", ch("Absents", "Présents"))
    clue_cells = sel("Clue cells", ch("Absentes", "Présentes"))
    nugent_lacto = models.PositiveSmallIntegerField("Lactobacilles", choices=LACTO, null=True, blank=True)
    nugent_gardnerella = models.PositiveSmallIntegerField("Gardnerella / Bacteroides", choices=GARDN,
                                                          null=True, blank=True)
    nugent_mobiluncus = models.PositiveSmallIntegerField("Mobiluncus (bacilles incurvés)", choices=MOBIL,
                                                         null=True, blank=True)
    nugent_score = models.PositiveSmallIntegerField(null=True, blank=True)
    diplocoques = sel("Diplocoques Gram négatif intracellulaires", ch("Absents", "Présents"))
    culture = sel("Résultat de la culture",
                  ch("Négative", "Positive", "Flore vaginale normale", "Flore polymicrobienne"))
    germes = models.CharField("Germe(s) identifié(s)", max_length=200, blank=True)

    class Meta:
        verbose_name = "résultat PV"
        verbose_name_plural = "résultats PV"


class AntibioticResult(models.Model):
    INTERP = [("S", "Sensible"), ("I", "Intermédiaire"), ("R", "Résistant")]
    item = models.ForeignKey("analyses.OrderItem", on_delete=models.CASCADE, related_name="antibiogramme")
    antibiotic = models.CharField("Antibiotique", max_length=80)
    interpretation = models.CharField("Interprétation", max_length=1, choices=INTERP)

    class Meta:
        unique_together = ("item", "antibiotic")
        ordering = ["id"]
