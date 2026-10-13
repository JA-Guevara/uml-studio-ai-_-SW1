"""Caso de uso registrar usuario («control» RegistroCtr)."""
from __future__ import annotations

from dataclasses import dataclass, field

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction

from diagramador.autenticacion.domain.errores import CorreoYaRegistrado
from diagramador.autenticacion.domain.reglas_registro import validar_nombre


@dataclass(frozen=True)
class DatosRegistro:
    """Datos de entrada del caso de uso; la contraseña no aparece en repr ni logs."""

    nombre: str
    correo: str
    password: str = field(repr=False)


class RegistrarUsuarioService:
    """Coordina reglas y persistencia del registro (CU01)."""

    def __init__(self, usuarios=None) -> None:
        self._usuarios = usuarios or get_user_model().objects

    def validar_correo(self, correo: str) -> None:
        """Lanza CorreoYaRegistrado si el correo ya tiene cuenta (flujo 5a)."""
        if self._usuarios.existe_correo(correo):
            raise CorreoYaRegistrado()

    def registrar(self, datos: DatosRegistro):
        """Valida nombre y correo, y crea el usuario con la contraseña cifrada."""
        validar_nombre(datos.nombre)
        self.validar_correo(datos.correo)
        try:
            with transaction.atomic():
                return self._usuarios.create_user(
                    correo=datos.correo,
                    nombre=datos.nombre,
                    password=datos.password,
                )
        except IntegrityError as exc:
            # Dos registros simultáneos con el mismo correo.
            raise CorreoYaRegistrado() from exc
