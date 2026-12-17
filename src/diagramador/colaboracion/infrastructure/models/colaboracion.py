"""Modelos ORM de colaboracion (PAQ-03)."""
from __future__ import annotations

import secrets
import uuid

from django.db import models


def _generar_token_seguro() -> str:
    return secrets.token_urlsafe(24)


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
