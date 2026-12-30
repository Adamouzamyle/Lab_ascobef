from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Role, Module


@admin.register(User)
class LabUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("LABCOM", {"fields": ("phone", "role")}),)
    list_display = ("username", "first_name", "last_name", "role", "is_active")


admin.site.register(Role)
admin.site.register(Module)