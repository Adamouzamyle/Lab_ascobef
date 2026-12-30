from django.urls import path
from . import mutuel_views, views

urlpatterns = [
    path("", views.admin_home, name="administration_index"),
    path("identite/", views.lab_settings, name="lab_settings"),
    path("mutuel/", mutuel_views.mutuel_settings, name="mutuel_settings"),
    path("mutuel/ligne/<int:pk>/supprimer/", mutuel_views.mutuel_remise_delete, name="mutuel_remise_delete"),
    path("mutuel/examen/ajouter/", mutuel_views.service_type_create, name="service_type_create"),
    path("sauvegardes/", views.backup_list, name="backup_list"),
    path("sauvegardes/creer/", views.backup_create, name="backup_create"),
    path("sauvegardes/<str:name>/", views.backup_download, name="backup_download"),
    path("serveur/", views.server_status, name="server_status"),
    path("journal/", views.audit_log, name="audit_log"),
]
