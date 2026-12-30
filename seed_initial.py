from apps.accounts.models import Module, Role

data = [
    ("patients", "Espace Patients", "Dossiers, inscriptions, historique et rendez-vous.", "bi-people", "patients_index"),
    ("analyses", "Analyse médicale", "Examens, prélèvements, résultats et validations.", "bi-eyedropper", "analyses_index"),
    ("personnel", "Espace Personnel", "Employés, médecins, fonctions et permissions.", "bi-person-badge", "personnel_index"),
    ("caisse", "Caisse", "Factures, paiements, recettes et dépenses.", "bi-cash-coin", "caisse_index"),
    ("administration", "Administration", "Configuration, sécurité, paramètres et sauvegardes.", "bi-gear", "administration_index"),
]

mods = {}
for i, (code, label, desc, icon, url) in enumerate(data, 1):
    mods[code], _ = Module.objects.update_or_create(
        code=code,
        defaults=dict(label=label, description=desc, icon=icon, url_name=url, ordre=i),
    )

roles = {
    "Administrateur général": list(mods),
    "Responsable du laboratoire": ["patients", "analyses", "personnel", "caisse"],
    "Agent d'accueil": ["patients"],
    "Technicien": ["analyses"],
    "Biologiste": ["analyses"],
    "Caissier": ["caisse"],
}

for name, codes in roles.items():
    role, _ = Role.objects.get_or_create(name=name)
    role.modules.set([mods[c] for c in codes])

print("Modules :", Module.objects.count(), "| Rôles :", Role.objects.count())