"""Enlaces compartidos de solo lectura o para unirse (CU15)."""
from __future__ import annotations

import uuid

from django.db import models

from .colaborador import ColaboradorDiagrama
from .tokens import _generar_token_seguro


class EnlaceCompartido(models.Model):
    """Enlace con vencimiento para vista pública de solo lectura o unión directa."""

    TIPO_SOLO_LECTURA = "solo_lectura"
    TIPO_UNIRSE = "unirse_colaboracion"
    TIPOS = (
        (TIPO_SOLO_LECTURA, "Vista pública de solo lectura"),
        (TIPO_UNIRSE, "Unirse como colaborador"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    diagrama = models.ForeignKey(
        "diagramas.Diagrama",
        on_delete=models.CASCADE,
        related_name="enlaces_compartidos",
    )
    creado_por = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.CASCADE,
        related_name="enlaces_creados",
    )
    token = models.CharField(max_length=64, unique=True, default=_generar_token_seguro)
    etiqueta = models.CharField(max_length=120, blank=True, default="")
    tipo = models.CharField(max_length=32, choices=TIPOS, default=TIPO_SOLO_LECTURA)
    rol_otorgado = models.CharField(
        max_length=20,
        choices=ColaboradorDiagrama.ROLES,
        default=ColaboradorDiagrama.ROL_LECTOR,
    )
    activo = models.BooleanField(default=True, db_index=True)
    expira_en = models.DateTimeField(null=True, blank=True)
    max_usos = models.PositiveIntegerField(null=True, blank=True)
    usos_actuales = models.PositiveIntegerField(default=0)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "colaboracion_enlace"
        verbose_name = "Enlace compartido"
        verbose_name_plural = "Enlaces compartidos"
        ordering = ["-fecha_creacion"]

    def __str__(self) -> str:
        return f"Enlace {self.tipo} ({self.diagrama_id})"
