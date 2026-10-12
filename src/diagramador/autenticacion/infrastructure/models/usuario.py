"""Entidad Usuario del sistema; tabla autenticacion_usuario (doc 13.4.2)."""
from __future__ import annotations

import uuid

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone

from diagramador.autenticacion.domain.reglas_registro import (
    normalizar_correo,
    normalizar_nombre,
)

from .managers import UsuarioManager


class Usuario(AbstractBaseUser, PermissionsMixin):
    """Usuario propio del sistema; se identifica por correo."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nombre = models.CharField("nombre", max_length=120)
    correo = models.EmailField("correo", max_length=254, unique=True)
    is_active = models.BooleanField("activo", default=True, db_column="activo")
    is_staff = models.BooleanField("acceso al admin", default=False)
    fecha_registro = models.DateTimeField(default=timezone.now, editable=False)

    objects = UsuarioManager()

    USERNAME_FIELD = "correo"
    EMAIL_FIELD = "correo"
    REQUIRED_FIELDS = ["nombre"]

    class Meta:
        db_table = "autenticacion_usuario"
        ordering = ["-fecha_registro"]
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"

    def clean(self) -> None:
        """Normaliza correo y nombre antes de guardar."""
        super().clean()
        self.correo = normalizar_correo(self.correo)
        self.nombre = normalizar_nombre(self.nombre)

    def __str__(self) -> str:
        return self.correo

    def get_full_name(self) -> str:
        """Nombre completo (lo usa el admin)."""
        return self.nombre

    def get_short_name(self) -> str:
        """Primer nombre (lo usa el admin)."""
        return self.nombre.split(" ", 1)[0] if self.nombre else ""
