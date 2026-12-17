"""Modelo ORM VersionDiagrama: snapshots inmutables en JSONB con hash SHA-256."""
from __future__ import annotations

import uuid

from django.db import models
from django.utils import timezone

from .diagrama import Diagrama


class VersionDiagrama(models.Model):
    """Versión guardada o respaldo automático previo a una restauración."""

    TIPO_MANUAL = "manual"
    TIPO_RESPALDO = "respaldo_restauracion"
    TIPOS = [
        (TIPO_MANUAL, "Versión manual"),
        (TIPO_RESPALDO, "Respaldo previo a restauración"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    diagrama = models.ForeignKey(
        Diagrama,
        on_delete=models.CASCADE,
        related_name="versiones",
    )
    numero = models.PositiveIntegerField("número")
    nombre = models.CharField("nombre", max_length=150)
    descripcion = models.TextField("descripción", blank=True, default="")
    tipo = models.CharField("tipo", max_length=32, choices=TIPOS, default=TIPO_MANUAL)
    instantanea = models.JSONField("instantánea")
    hash_contenido = models.CharField("hash SHA-256", max_length=64)
    creado_por = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="versiones_creadas",
    )
    fecha_creacion = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "diagramas_version"
        ordering = ["-numero"]
        verbose_name = "versión de diagrama"
        verbose_name_plural = "versiones de diagrama"
        constraints = [
            models.UniqueConstraint(
                fields=["diagrama", "numero"],
                name="uq_diagrama_numero_version",
            )
        ]

    def __str__(self) -> str:
        return f"v{self.numero} · {self.nombre}"
