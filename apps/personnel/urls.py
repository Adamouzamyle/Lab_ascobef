from django.urls import path
from . import views

urlpatterns = [
    path("", views.employee_list, name="personnel_index"),
    path("employes/nouveau/", views.employee_create, name="employee_create"),
    path("employes/<int:pk>/", views.employee_detail, name="employee_detail"),
    path("employes/<int:pk>/modifier/", views.employee_update, name="employee_update"),
    path("employes/<int:pk>/compte/", views.account_create, name="account_create"),
    path("employes/<int:pk>/compte/basculer/", views.account_toggle, name="account_toggle"),
    path("employes/<int:pk>/compte/mot-de-passe/", views.account_reset, name="account_reset"),
    path("roles/", views.role_list, name="role_list"),
    path("roles/nouveau/", views.role_edit, name="role_create"),
    path("roles/<int:pk>/", views.role_edit, name="role_edit"),
    path("connexions/", views.login_history, name="login_history"),
]