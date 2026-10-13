"""Formulario de registro («boundary» RegistroUI)."""
from __future__ import annotations

from django import forms
from django.contrib.auth.password_validation import validate_password

from diagramador.autenticacion.domain.errores import DatosRegistroInvalidos
from diagramador.autenticacion.domain.reglas_registro import (
    normalizar_correo,
    validar_confirmacion,
    validar_nombre,
)
from diagramador.autenticacion.models import Usuario

from .services import DatosRegistro


class RegistroForm(forms.Form):
    """Valida la entrada del registro; la persistencia la hace el servicio."""

    nombre = forms.CharField(
        max_length=120,
        label="Nombre",
        widget=forms.TextInput(
            attrs={
                "autocomplete": "name",
                "placeholder": "Ana Pérez",
                "aria-describedby": "id_nombre-feedback",
            }
        ),
    )
    correo = forms.EmailField(
        max_length=254,
        label="Correo",
        widget=forms.EmailInput(
            attrs={
                "autocomplete": "email",
                "placeholder": "tu@correo.com",
                "aria-describedby": "id_correo-feedback",
            }
        ),
    )
    password = forms.CharField(
        strip=False,
        label="Contraseña",
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "new-password",
                "placeholder": "Mínimo 8 caracteres",
                "aria-describedby": "id_password-feedback",
            }
        ),
    )
    confirmacion = forms.CharField(
        strip=False,
        label="Confirmar contraseña",
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "new-password",
                "placeholder": "Repite la contraseña",
                "aria-describedby": "id_confirmacion-feedback",
            }
        ),
    )

    def clean_nombre(self) -> str:
        """Aplica la regla de dominio del nombre."""
        try:
            return validar_nombre(self.cleaned_data["nombre"])
        except DatosRegistroInvalidos as exc:
            raise forms.ValidationError(exc.mensaje) from exc

    def clean_correo(self) -> str:
        """Guarda y compara el correo en minúsculas."""
        return normalizar_correo(self.cleaned_data["correo"])

    def clean(self) -> dict:
        """Coincidencia de contraseñas y fortaleza (validadores de Django)."""
        cleaned = super().clean()
        password = cleaned.get("password")
        confirmacion = cleaned.get("confirmacion")
        if password is not None and confirmacion is not None:
            try:
                validar_confirmacion(password, confirmacion)
            except DatosRegistroInvalidos as exc:
                self.add_error("confirmacion", exc.mensaje)
        if password:
            try:
                validate_password(
                    password,
                    user=Usuario(
                        correo=cleaned.get("correo", ""),
                        nombre=cleaned.get("nombre", ""),
                    ),
                )
            except forms.ValidationError as exc:
                self.add_error("password", exc.messages)
        return cleaned

    def a_datos(self):
        """Arma el DatosRegistro desde cleaned_data."""
        return DatosRegistro(
            nombre=self.cleaned_data["nombre"],
            correo=self.cleaned_data["correo"],
            password=self.cleaned_data["password"],
        )
