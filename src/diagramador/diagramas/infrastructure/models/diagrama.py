"""Modelo ORM Diagrama: guarda el lienzo UML 2.5 y el tema Flutter en JSONB."""
from __future__ import annotations

import secrets
import uuid

from django.db import models
from django.utils import timezone


def _generar_slug() -> str:
    return secrets.token_urlsafe(7).replace("_", "-").lower()[:12]


def _lienzo_vacio() -> dict:
    return {"esquema_version": 2, "clases": [], "relaciones": [], "notas": [], "metadatos": {}}


class Diagrama(models.Model):
    """Diagrama de clases UML 2.5 (tabla diagramas_diagrama)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    slug = models.CharField("código corto", max_length=32, unique=True, default=_generar_slug)
    propietario = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.CASCADE,
        related_name="diagramas_propios",
    )
    titulo = models.CharField("título", max_length=150)
    descripcion = models.TextField("descripción", blank=True, default="")
    lienzo = models.JSONField("lienzo UML", default=_lienzo_vacio)
    tema_flutter = models.JSONField("configuración visual Flutter", default=dict, blank=True)
    revision = models.PositiveIntegerField("revisión", default=1)
    es_plantilla = models.BooleanField("es plantilla", default=False)
    eliminado = models.BooleanField("eliminado", default=False)
    fecha_creacion = models.DateTimeField(default=timezone.now, editable=False)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "diagramas_diagrama"
        ordering = ["-fecha_actualizacion"]
        verbose_name = "diagrama"
        verbose_name_plural = "diagramas"
        indexes = [
            models.Index(fields=["propietario", "eliminado"]),
            models.Index(fields=["slug"]),
        ]

    def __str__(self) -> str:
        return f"{self.titulo} ({self.slug})"
