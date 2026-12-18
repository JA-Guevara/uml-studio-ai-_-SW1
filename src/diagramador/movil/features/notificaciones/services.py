"""Servicios móviles de notificaciones e invitaciones pendientes."""
from __future__ import annotations

from django.utils import timezone

from diagramador.colaboracion import api as colaboracion_api
from diagramador.movil.domain.reglas import filtrar_por_desde, parsear_fecha_iso


def listar_notificaciones_movil(usuario, *, desde: str | None = None) -> dict:
    corte = parsear_fecha_iso(desde)
    bandeja = colaboracion_api.listar_bandeja_usuario(usuario)
    notificaciones = filtrar_por_desde(bandeja["notificaciones"], "fecha_creacion", corte)
    invitaciones = filtrar_por_desde(bandeja["invitaciones"], "fecha_creacion", corte)
    return {
        "notificaciones": notificaciones,
        "invitaciones": invitaciones,
        "no_leidas": bandeja["no_leidas"],
        "actualizado_en": timezone.now().isoformat(),
    }


def marcar_leida_movil(usuario, notificacion_id: str) -> dict | None:
    if not colaboracion_api.marcar_notificacion_leida(usuario, notificacion_id):
        return None
    return {
        "ok": True,
        "mensaje": "Notificación marcada como leída.",
        "actualizado_en": timezone.now().isoformat(),
    }


def responder_invitacion_movil(usuario, invitacion_id: str, *, decision: str) -> dict:
    aceptar = (decision or "").strip().lower() == "aceptar"
    diagrama = colaboracion_api.responder_invitacion(usuario, invitacion_id, aceptar=aceptar)
    if aceptar and diagrama:
        msg = f"Invitación aceptada para «{diagrama['titulo']}»."
    else:
        msg = "Invitación rechazada."
    return {
        "ok": True,
        "mensaje": msg,
        "actualizado_en": timezone.now().isoformat(),
    }
