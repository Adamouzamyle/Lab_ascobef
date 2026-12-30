from apps.accounts.models import Role

n = Role.objects.filter(name__in=["Biologiste", "Administrateur général"]).update(can_validate=True)
print("Roles pouvant valider :", n)