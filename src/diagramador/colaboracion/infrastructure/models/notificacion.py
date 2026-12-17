"""Notificaciones en la app y suscripciones Web Push (CU16)."""
from __future__ import annotations

import uuid

from django.db import models


class Notificacion(models.Model):
    """Notificación in-app para invitaciones, cambios relevantes y avisos."""

    TIPO_INVITACION = "invitacion"
    TIPO_CAMBIO = "cambio_diagrama"
    TIPO_ROL = "cambio_rol"
    TIPO_SISTEMA = "sistema"
    TIPOS = (
        (TIPO_INVITACION, "Invitación"),
        (TIPO_CAMBIO, "Cambio en diagrama"),
        (TIPO_ROL, "Cambio de rol"),
        (TIPO_SISTEMA, "Sistema"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.CASCADE,
        related_name="notificaciones",
    )
    diagrama = models.ForeignKey(
        "diagramas.Diagrama",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="notificaciones",
    )
    tipo = models.CharField(max_length=32, choices=TIPOS, default=TIPO_SISTEMA)
    titulo = models.CharField(max_length=160)
    cuerpo = models.TextField(blank=True, default="")
    enlace = models.CharField(max_length=300, blank=True, default="")
    leida = models.BooleanField(default=False, db_index=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "colaboracion_notificacion"
        verbose_name = "Notificación"
        verbose_name_plural = "Notificaciones"
        ordering = ["-fecha_creacion"]
        indexes = [
            models.Index(fields=["usuario", "leida", "-fecha_creacion"], name="idx_notif_usr_leida"),
        ]

    def __str__(self) -> str:
        return f"{self.titulo} → {self.usuario_id}"


class SuscripcionPush(models.Model):
    """Suscripción Web Push (VAPID) del navegador de un usuario."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.CASCADE,
        related_name="suscripciones_push",
    )
    endpoint = models.URLField(max_length=500, unique=True)
    p256dh = models.CharField(max_length=255)
    auth = models.CharField(max_length=255)
    activa = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "colaboracion_suscripcion_push"
        verbose_name = "Suscripción Web Push"
        verbose_name_plural = "Suscripciones Web Push"

    def __str__(self) -> str:
        return f"Push {self.usuario_id}"
