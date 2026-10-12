"""Registro de Usuario en el admin de Django (doc 14.4)."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import AdminUserCreationForm, UserChangeForm

from .models import Usuario


class UsuarioCreationForm(AdminUserCreationForm):
    """Alta de usuarios desde el admin; sin campo username."""

    class Meta:
        model = Usuario
        fields = ("correo", "nombre")


class UsuarioChangeForm(UserChangeForm):
    """Edición de usuarios desde el admin."""

    class Meta:
        model = Usuario
        fields = ("correo", "nombre", "is_active", "is_staff")


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    """Listado y edición de usuarios."""

    form = UsuarioChangeForm
    add_form = UsuarioCreationForm
    list_display = ("correo", "nombre", "is_active", "is_staff", "fecha_registro")
    search_fields = ("correo", "nombre")
    ordering = ("correo",)
    list_filter = ("is_active", "is_staff")
    readonly_fields = ("fecha_registro", "last_login")
    fieldsets = (
        ("Cuenta", {"fields": ("correo", "password")}),
        ("Datos", {"fields": ("nombre",)}),
        (
            "Permisos",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Fechas", {"fields": ("last_login", "fecha_registro")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("correo", "nombre", "password1", "password2"),
            },
        ),
    )
