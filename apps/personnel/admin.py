from django.contrib import admin
from .models import Employee, EmployeeCounter, Service

admin.site.register(Service)
admin.site.register(EmployeeCounter)


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("matricule", "nom", "prenom", "fonction", "service", "actif")
    search_fields = ("matricule", "nom", "prenom")
    readonly_fields = ("matricule",)