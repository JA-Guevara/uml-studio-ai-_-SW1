"""Integrantes de un diagrama con su rol (CU07)."""
from __future__ import annotations

import uuid

from django.db import models


class ColaboradorDiagrama(models.Model):
    """Miembro explícito de un diagrama con rol editor o lector."""

    ROL_EDITOR = "editor"
    ROL_LECTOR = "lector"
    ROLES = (
        (ROL_EDITOR, "Editor"),
        (ROL_LECTOR, "Lector"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    diagrama = models.ForeignKey(
        "diagramas.Diagrama",
        on_delete=models.CASCADE,
        related_name="colaboradores",
    )
    usuario = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.CASCADE,
        related_name="colaboraciones_diagrama",
    )
    rol = models.CharField(max_length=20, choices=ROLES, default=ROL_LECTOR)
    agregado_por = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="colaboradores_agregados",
    )
    fecha_ingreso = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "colaboracion_colaborador"
        verbose_name = "Colaborador de diagrama"
        verbose_name_plural = "Colaboradores de diagrama"
        constraints = [
            models.UniqueConstraint(
                fields=["diagrama", "usuario"],
                name="uq_colaboracion_diagrama_usuario",
            )
        ]
        indexes = [
            models.Index(fields=["usuario", "rol"], name="idx_colab_usr_rol"),
        ]

    def __str__(self) -> str:
        return f"{self.usuario_id} ({self.rol}) en {self.diagrama_id}"
