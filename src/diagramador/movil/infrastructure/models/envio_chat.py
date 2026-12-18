"""Registro de idempotencia de los mensajes reintentados por clientes móviles."""
from django.conf import settings
from django.db import models


class EnvioChatMovil(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    diagrama_id = models.UUIDField()
    id_local = models.CharField(max_length=120)
    canal = models.CharField(max_length=20)
    tipo = models.CharField(max_length=20)
    mensaje_hash = models.CharField(max_length=64)
    respuesta = models.JSONField(default=dict)
    creado_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "movil_envio_chat"
        constraints = [models.UniqueConstraint(fields=["usuario", "diagrama_id", "id_local"], name="uq_movil_envio_chat")]
