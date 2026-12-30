from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="dashboard"),
    path("manifest.json", views.pwa_manifest, name="pwa_manifest"),
    path("sw.js", views.pwa_service_worker, name="pwa_sw"),
    path("offline/", views.pwa_offline, name="pwa_offline"),
]
