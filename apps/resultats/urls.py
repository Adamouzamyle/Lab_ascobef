from django.urls import path
from . import views

urlpatterns = [
    path("<int:pk>/", views.result_entry, name="result_entry"),
    path("<int:pk>/imprimer/", views.result_print, name="result_print"),
]
