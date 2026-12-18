"""Emisión en tiempo real de notificaciones personales vía Django Channels."""
from __future__ import annotations

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction


def grupo_notificaciones_usuario(usuario_id) -> str:
    return f"notificaciones_{str(usuario_id).replace('-', '')}"


def emitir_notificacion_ws(
    usuario_id,
    *,
    titulo: str,
    cuerpo: str = "",
    enlace: str = "",
    tipo: str = "invitacion",
) -> None:
    """Avisa después de confirmar la notificación en BD para que REST ya la pueda leer."""
    evento = {
        "type": "notificacion.nueva",
        "titulo": titulo[:160],
        "cuerpo": cuerpo[:260],
        "enlace": enlace,
        "tipo_aviso": tipo,
    }

    def difundir() -> None:
        capa = get_channel_layer()
        if capa is None:
            return
        try:
            async_to_sync(capa.group_send)(grupo_notificaciones_usuario(usuario_id), evento)
        except Exception:
            pass

    transaction.on_commit(difundir)
