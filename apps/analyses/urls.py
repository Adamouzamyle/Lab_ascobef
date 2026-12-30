from django.urls import path
from . import views, workflow

urlpatterns = [
    path("", views.order_list, name="analyses_index"),
    path("catalogue/", views.exam_catalogue, name="exam_catalogue"),
    path("catalogue/nouveau/", views.exam_edit, name="exam_create"),
    path("catalogue/<int:pk>/", views.exam_edit, name="exam_update"),
    path("demandes/nouvelle/<int:patient_pk>/", views.order_create, name="order_create"),
    path("demandes/<int:pk>/", workflow.order_detail, name="order_detail"),
    path("demandes/<int:pk>/prelevement/", workflow.order_collect, name="order_collect"),
    path("demandes/<int:pk>/demarrer/", workflow.order_start, name="order_start"),
    path("demandes/<int:pk>/resultats/", workflow.order_results, name="order_results"),
    path("demandes/<int:pk>/valider/", workflow.order_validate, name="order_validate"),
    path("demandes/<int:pk>/renvoyer/", workflow.order_reject, name="order_reject"),
    path("demandes/<int:pk>/annuler/", workflow.order_cancel, name="order_cancel"),
    path("demandes/<int:pk>/rapport/", workflow.order_report, name="order_report"),
]