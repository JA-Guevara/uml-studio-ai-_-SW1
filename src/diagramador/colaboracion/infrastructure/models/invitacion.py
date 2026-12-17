"""Invitaciones por correo con vencimiento (CU07, CU16)."""
from __future__ import annotations

import uuid

from django.db import models

from .colaborador import ColaboradorDiagrama
from .tokens import _generar_token_seguro


class InvitacionColaboracion(models.Model):
    """Invitación por correo a colaborar en un diagrama."""

    ESTADO_PENDIENTE = "pendiente"
    ESTADO_ACEPTADA = "aceptada"
    ESTADO_RECHAZADA = "rechazada"
    ESTADO_REVOCADA = "revocada"
    ESTADO_EXPIRADA = "expirada"
    ESTADOS = (
        (ESTADO_PENDIENTE, "Pendiente"),
        (ESTADO_ACEPTADA, "Aceptada"),
        (ESTADO_RECHAZADA, "Rechazada"),
        (ESTADO_REVOCADA, "Revocada"),
        (ESTADO_EXPIRADA, "Expirada"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    diagrama = models.ForeignKey(
        "diagramas.Diagrama",
        on_delete=models.CASCADE,
        related_name="invitaciones",
    )
    invitado_por = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.CASCADE,
        related_name="invitaciones_enviadas",
    )
    usuario_invitado = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="invitaciones_recibidas",
    )
    correo_destino = models.EmailField(db_index=True)
    rol = models.CharField(
        max_length=20,
        choices=ColaboradorDiagrama.ROLES,
        default=ColaboradorDiagrama.ROL_EDITOR,
    )
    token = models.CharField(max_length=64, unique=True, default=_generar_token_seguro)
    estado = models.CharField(max_length=20, choices=ESTADOS, default=ESTADO_PENDIENTE, db_index=True)
    mensaje = models.CharField(max_length=280, blank=True, default="")
    expira_en = models.DateTimeField()
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_respuesta = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "colaboracion_invitacion"
        verbose_name = "Invitación de colaboración"
        verbose_name_plural = "Invitaciones de colaboración"
        ordering = ["-fecha_creacion"]
        indexes = [
            models.Index(fields=["correo_destino", "estado"], name="idx_inv_correo_estado"),
            models.Index(fields=["diagrama", "estado"], name="idx_inv_diag_estado"),
        ]

    def __str__(self) -> str:
        return f"Invitación a {self.correo_destino} ({self.estado})"
