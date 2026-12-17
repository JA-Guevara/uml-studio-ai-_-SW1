"""Modelos ORM de generacion (PAQ-06): registro de artefactos generados."""
from __future__ import annotations

import uuid

from django.db import models


class ArtefactoGenerado(models.Model):
    """Historial de generaciones ejecutadas (backend, móvil o fullstack)."""

    TIPO_BACKEND = "backend"
    TIPO_MOVIL = "movil"
    TIPO_FULLSTACK = "fullstack"
    TIPOS = (
        (TIPO_BACKEND, "Backend Spring Boot"),
        (TIPO_MOVIL, "App Móvil Flutter"),
        (TIPO_FULLSTACK, "Full-Stack Coordinado"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    diagrama = models.ForeignKey(
        "diagramas.Diagrama",
        on_delete=models.CASCADE,
        related_name="artefactos_generados",
    )
    generado_por = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="artefactos_generados",
    )
    tipo = models.CharField(max_length=24, choices=TIPOS, default=TIPO_FULLSTACK)
    canonical_hash = models.CharField(max_length=32, db_index=True)
    total_archivos = models.PositiveIntegerField(default=0)
    tamano_bytes = models.PositiveIntegerField(default=0)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "generacion_artefacto"
        verbose_name = "Artefacto generado"
        verbose_name_plural = "Artefactos generados"
        ordering = ["-fecha_creacion"]
