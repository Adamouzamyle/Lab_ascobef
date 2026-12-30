from django.urls import path
from . import views

urlpatterns = [
    path("", views.caisse_home, name="caisse_index"),
    path("ouvrir/", views.session_open, name="session_open"),
    path("cloturer/", views.session_close, name="session_close"),
    path("sessions/", views.session_list, name="session_list"),
    path("sessions/<int:pk>/", views.session_detail, name="session_detail"),
    path("factures/", views.invoice_list, name="invoice_list"),
    path("factures/nouvelle/<int:order_pk>/", views.invoice_create, name="invoice_create"),
    path("factures/<int:pk>/", views.invoice_detail, name="invoice_detail"),
    path("factures/<int:pk>/paiement/", views.payment_create, name="payment_create"),
    path("factures/<int:pk>/annuler/", views.invoice_cancel, name="invoice_cancel"),
    path("factures/<int:pk>/imprimer/", views.invoice_print, name="invoice_print"),
    path("paiements/<int:pk>/recu/", views.payment_receipt, name="payment_receipt"),
    path("paiements/<int:pk>/annuler/", views.payment_cancel, name="payment_cancel"),
    path("depenses/", views.expense_list, name="expense_list"),
    path("depenses/<int:pk>/annuler/", views.expense_cancel, name="expense_cancel"),
    path("rapports/", views.report, name="caisse_report"),
]
