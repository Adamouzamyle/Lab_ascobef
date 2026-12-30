from apps.personnel.models import Service

for nom in ["Accueil", "Laboratoire", "Caisse et comptabilité", "Direction"]:
    Service.objects.get_or_create(name=nom)
print("Services :", Service.objects.count())