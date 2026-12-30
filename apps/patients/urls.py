from django.urls import path
from . import views

urlpatterns = [
    path("", views.patient_list, name="patients_index"),
    path("nouveau/", views.patient_create, name="patient_create"),
    path("<int:pk>/", views.patient_detail, name="patient_detail"),
    path("<int:pk>/modifier/", views.patient_update, name="patient_update"),
    path("<int:pk>/analyses/ajouter/", views.patient_add_analysis, name="patient_add_analysis"),
    path("analyses/<int:pk>/retirer/", views.patient_remove_analysis, name="patient_remove_analysis"),
]
