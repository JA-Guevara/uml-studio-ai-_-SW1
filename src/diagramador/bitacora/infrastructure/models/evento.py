"""Modelo ORM de respaldo persistente para bitácora (PostgreSQL)."""
from __future__ import annotations

import uuid

from django.db import models


class EventoBitacora(models.Model):
    """Registro auditable de cada acción sobre un diagrama (quién, qué, origen, cuándo)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    diagrama = models.ForeignKey(
        "diagramas.Diagrama",
        on_delete=models.CASCADE,
        related_name="eventos_bitacora",
    )
    usuario = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="eventos_bitacora",
    )
    origen = models.CharField(max_length=24, default="ui", db_index=True)
    accion = models.CharField(max_length=80, db_index=True)
    resumen = models.CharField(max_length=260)
    metadatos = models.JSONField(default=dict, blank=True)
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "bitacora_evento"
        verbose_name = "Evento de bitácora"
        verbose_name_plural = "Eventos de bitácora"
        ordering = ["-fecha"]
        indexes = [
            models.Index(fields=["diagrama", "-fecha"], name="idx_bitacora_diag_fecha"),
        ]

    def __str__(self) -> str:
        return f"[{self.origen}] {self.accion}: {self.resumen[:50]}"
