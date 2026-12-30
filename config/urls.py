from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("compte/", include("apps.accounts.urls")),
    path("patients/", include("apps.patients.urls")),
    path("analyses/", include("apps.analyses.urls")),
    path("personnel/", include("apps.personnel.urls")),
    path("caisse/", include("apps.caisse.urls")),
    path("administration/", include("apps.administration.urls")),
    path("resultats/", include("apps.resultats.urls")),
    path("", include("apps.dashboard.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
