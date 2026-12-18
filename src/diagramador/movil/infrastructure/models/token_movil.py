"""Modelo ORM TokenMovil: token Bearer cifrado con SHA-256, vencimiento y revocación."""
from __future__ import annotations

import uuid

from django.db import models
from django.utils import timezone


class TokenMovil(models.Model):
    """Token opaco por dispositivo móvil (solo se persiste el hash SHA-256)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    usuario = models.ForeignKey(
        "autenticacion.Usuario",
        on_delete=models.CASCADE,
        related_name="tokens_moviles",
    )
    token_hash = models.CharField(max_length=64, unique=True)
    dispositivo = models.CharField(max_length=120, default="Cliente móvil")
    creado_en = models.DateTimeField(default=timezone.now, editable=False)
    expira_en = models.DateTimeField(db_index=True)
    ultimo_uso = models.DateTimeField(null=True, blank=True)
    revocado = models.BooleanField(default=False, db_index=True)

    class Meta:
        db_table = "movil_token"
        verbose_name = "Token móvil"
        verbose_name_plural = "Tokens móviles"
        ordering = ["-creado_en"]
        indexes = [
            models.Index(fields=["usuario", "revocado", "expira_en"], name="idx_token_movil_activo"),
        ]

    def __str__(self) -> str:
        estado = "revocado" if self.revocado else "activo"
        return f"TokenMovil({self.dispositivo}, {estado})"
