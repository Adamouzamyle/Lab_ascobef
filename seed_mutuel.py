from apps.administration.models import ServiceType

for nom in ["Analyse médicale", "Consultation", "Échographie", "Radiographie",
            "Électrocardiogramme (ECG)", "Soins infirmiers"]:
    ServiceType.objects.get_or_create(nom=nom)
print("Examens medicaux :", ServiceType.objects.count())
