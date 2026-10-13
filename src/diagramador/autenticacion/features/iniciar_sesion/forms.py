"""Formulario de inicio de sesión («boundary» LoginUI)."""
from __future__ import annotations

from django import forms

from diagramador.autenticacion.domain.reglas_registro import normalizar_correo


class LoginForm(forms.Form):
    """Solo formato; la verificación de credenciales la hace el servicio."""

    correo = forms.EmailField(
        max_length=254,
        label="Correo",
        widget=forms.EmailInput(
            attrs={"autocomplete": "username", "autofocus": True}
        ),
    )
    password = forms.CharField(
        strip=False,
        label="Contraseña",
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    def clean_correo(self) -> str:
        """Normaliza el correo antes de pasarlo al servicio."""
        return normalizar_correo(self.cleaned_data["correo"])
