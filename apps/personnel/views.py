from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.decorators import module_required
from apps.accounts.models import LoginEvent, Role
from .forms import AccountForm, EmployeeForm, PasswordForm, RoleForm, is_admin
from .models import Employee

User = get_user_model()


@module_required("personnel")
def employee_list(request):
    q = request.GET.get("q", "").strip()
    etat = request.GET.get("etat", "")
    qs = Employee.objects.select_related("service", "user", "user__role")
    if q:
        qs = qs.filter(Q(nom__icontains=q) | Q(prenom__icontains=q)
                       | Q(matricule__icontains=q) | Q(fonction__icontains=q))
    if etat == "actif":
        qs = qs.filter(actif=True)
    elif etat == "inactif":
        qs = qs.filter(actif=False)
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    return render(request, "personnel/employee_list.html", {"page": page, "q": q, "etat": etat})


@module_required("personnel")
def employee_create(request):
    form = EmployeeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        emp = form.save()
        messages.success(request, f"Employé enregistré : {emp.matricule}")
        return redirect("employee_detail", pk=emp.pk)
    return render(request, "personnel/form_page.html", {
        "form": form, "titre": "Nouvel employé", "retour": "personnel_index", "onglet": "employes"})


@module_required("personnel")
def employee_detail(request, pk):
    emp = get_object_or_404(Employee.objects.select_related("service", "user", "user__role"), pk=pk)
    return render(request, "personnel/employee_detail.html", {"emp": emp, "onglet": "employes"})


@module_required("personnel")
def employee_update(request, pk):
    emp = get_object_or_404(Employee, pk=pk)
    form = EmployeeForm(request.POST or None, instance=emp)
    if request.method == "POST" and form.is_valid():
        form.save()
        if emp.user_id:
            u = emp.user
            u.first_name, u.last_name, u.email = emp.prenom, emp.nom, emp.email
            u.save(update_fields=["first_name", "last_name", "email"])
        messages.success(request, "Fiche employé mise à jour.")
        return redirect("employee_detail", pk=emp.pk)
    return render(request, "personnel/form_page.html", {
        "form": form, "titre": f"Modifier {emp.matricule}", "retour": "personnel_index", "onglet": "employes"})


@module_required("personnel")
def account_create(request, pk):
    emp = get_object_or_404(Employee, pk=pk)
    if emp.user_id:
        messages.error(request, "Cet employé a déjà un compte.")
        return redirect("employee_detail", pk=pk)
    form = AccountForm(request.POST or None, request_user=request.user)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            user = User(username=form.cleaned_data["username"], first_name=emp.prenom,
                        last_name=emp.nom, email=emp.email, role=form.cleaned_data["role"],
                        is_active=emp.actif)
            user.set_password(form.cleaned_data["password1"])
            user.save()
            emp.user = user
            emp.save(update_fields=["user"])
        messages.success(request, f"Compte créé : {user.username}")
        return redirect("employee_detail", pk=pk)
    return render(request, "personnel/form_page.html", {
        "form": form, "titre": f"Créer un compte pour {emp.prenom} {emp.nom}",
        "retour": "personnel_index", "onglet": "employes"})


def _compte_modifiable(request, emp):
    if not emp.user_id:
        raise PermissionDenied
    if emp.user.is_superuser and not request.user.is_superuser:
        raise PermissionDenied
    if emp.user.role and emp.user.role.modules.filter(code="administration").exists() and not is_admin(request.user):
        raise PermissionDenied


@module_required("personnel")
@require_POST
def account_toggle(request, pk):
    emp = get_object_or_404(Employee.objects.select_related("user"), pk=pk)
    _compte_modifiable(request, emp)
    if emp.user_id == request.user.pk:
        messages.error(request, "Vous ne pouvez pas désactiver votre propre compte.")
        return redirect("employee_detail", pk=pk)
    emp.user.is_active = not emp.user.is_active
    emp.user.save(update_fields=["is_active"])
    messages.success(request, "Compte activé." if emp.user.is_active else "Compte désactivé.")
    return redirect("employee_detail", pk=pk)


@module_required("personnel")
def account_reset(request, pk):
    emp = get_object_or_404(Employee.objects.select_related("user"), pk=pk)
    _compte_modifiable(request, emp)
    form = PasswordForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        emp.user.set_password(form.cleaned_data["password1"])
        emp.user.save(update_fields=["password"])
        messages.success(request, "Mot de passe réinitialisé.")
        return redirect("employee_detail", pk=pk)
    return render(request, "personnel/form_page.html", {
        "form": form, "titre": f"Réinitialiser le mot de passe de {emp.user.username}",
        "retour": "personnel_index", "onglet": "employes"})


@module_required("personnel")
def role_list(request):
    roles = Role.objects.prefetch_related("modules")
    return render(request, "personnel/role_list.html", {"roles": roles, "onglet": "roles"})


@module_required("personnel")
def role_edit(request, pk=None):
    role = get_object_or_404(Role, pk=pk) if pk else Role()
    if pk and role.modules.filter(code="administration").exists() and not is_admin(request.user):
        raise PermissionDenied
    form = RoleForm(request.POST or None, instance=role, request_user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Rôle enregistré.")
        return redirect("role_list")
    return render(request, "personnel/form_page.html", {
        "form": form, "titre": "Modifier le rôle" if pk else "Nouveau rôle",
        "retour": "role_list", "onglet": "roles"})


@module_required("personnel")
def login_history(request):
    q = request.GET.get("q", "").strip()
    qs = LoginEvent.objects.all()
    if q:
        qs = qs.filter(username__icontains=q)
    page = Paginator(qs, 50).get_page(request.GET.get("page"))
    return render(request, "personnel/login_history.html", {"page": page, "q": q, "onglet": "connexions"})