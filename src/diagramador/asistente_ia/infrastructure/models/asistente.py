"""Modelos ORM de asistente_ia (PAQ-04): chat grupal, solicitudes confirmables y base RAG."""
from __future__ import annotations

import uuid

from django.db import models


class MensajeAsistente(models.Model):
    """Historial del chat con la IA en un diagrama: canal grupal (@IA) y canal privado personal."""

    ROL_USUARIO = "usuario"
    ROL_ASISTENTE = "asistente"
    ROLES = (
        (ROL_USUARIO, "Usuario"),
        (ROL_ASISTENTE, "Asistente IA"),
    )

    CANAL_GRUPAL = "grupal"
    CANAL_PRIVADO = "privado"
    CANALES = (
        (CANAL_GRUPAL, "Chat grupal (equipo + @IA)"),
        (CANAL_PRIVADO, "Chat personal con IA"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    diagrama = models.ForeignKey(
        "diagramas.Diagrama",
        on_delete=models.CASCADE,
        related_name="mensajes_ia",
    )
    usuario = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="mensajes_ia",
    )
    canal = models.CharField(
        max_length=16,
        choices=CANALES,
        default=CANAL_GRUPAL,
        db_index=True,
    )
    propietario_canal = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="mensajes_ia_privados",
    )
    rol = models.CharField(max_length=20, choices=ROLES, default=ROL_USUARIO)
    contenido = models.TextField()
    motor = models.CharField(max_length=60, blank=True, default="")
    intencion = models.CharField(max_length=40, blank=True, default="")
    proactivo = models.BooleanField(default=False)
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "asistente_ia_mensaje"
        verbose_name = "Mensaje de asistente IA"
        verbose_name_plural = "Mensajes de asistente IA"
        ordering = ["fecha"]
        indexes = [
            models.Index(fields=["diagrama", "fecha"], name="idx_ia_msg_diag_fecha"),
            models.Index(
                fields=["diagrama", "canal", "propietario_canal", "fecha"],
                name="idx_ia_msg_canal_fecha",
            ),
        ]

    def __str__(self) -> str:
        return f"[{self.rol}] {self.contenido[:45]}"


class SolicitudAccionIA(models.Model):
    """Propuesta de cambios UML generada por la IA que espera confirmación humana."""

    ESTADO_PENDIENTE = "pendiente"
    ESTADO_APLICADA = "aplicada"
    ESTADO_RECHAZADA = "rechazada"
    ESTADOS = (
        (ESTADO_PENDIENTE, "Pendiente"),
        (ESTADO_APLICADA, "Aplicada"),
        (ESTADO_RECHAZADA, "Rechazada"),
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    diagrama = models.ForeignKey(
        "diagramas.Diagrama",
        on_delete=models.CASCADE,
        related_name="solicitudes_ia",
    )
    mensaje = models.OneToOneField(
        MensajeAsistente,
        on_delete=models.CASCADE,
        related_name="solicitud",
    )
    solicitada_por = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="solicitudes_ia_originadas",
    )
    resuelta_por = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="solicitudes_ia_resueltas",
    )
    acciones = models.JSONField(default=list)
    riesgo = models.CharField(max_length=20, default="bajo")
    estado = models.CharField(max_length=20, choices=ESTADOS, default=ESTADO_PENDIENTE, db_index=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_resolucion = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "asistente_ia_solicitud"
        verbose_name = "Solicitud de acción IA"
        verbose_name_plural = "Solicitudes de acciones IA"
        ordering = ["-fecha_creacion"]


class DocumentoConocimiento(models.Model):
    """Base de conocimiento vectorial (compatible con pgvector y similitud coseno en Python)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    clave = models.CharField(max_length=120, unique=True)
    diagrama = models.ForeignKey(
        "diagramas.Diagrama",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="documentos_rag",
    )
    titulo = models.CharField(max_length=200)
    contenido = models.TextField()
    embedding = models.JSONField(default=list)
    embedding_motor = models.CharField(max_length=150, default="local-ngram", blank=True)
    actualizado = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "asistente_ia_conocimiento"
        verbose_name = "Documento RAG vectorial"
        verbose_name_plural = "Documentos RAG vectoriales"
