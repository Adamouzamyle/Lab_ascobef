from django.contrib import admin
from .models import Patient, PatientCounter


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ("numero", "nom", "prenom", "telephone", "created_at")
    search_fields = ("numero", "nom", "prenom", "telephone")
    readonly_fields = ("numero", "created_at", "created_by")


admin.site.register(PatientCounter)