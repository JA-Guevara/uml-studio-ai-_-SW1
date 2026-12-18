"""Servicios móviles de chat (grupal con @IA y privado 1-a-1) + confirmación de propuestas."""
from __future__ import annotations

from hashlib import sha256

from django.db import transaction
from django.utils import timezone

from diagramador.asistente_ia import api as asistente_api
from diagramador.colaboracion import api as colaboracion_api
from diagramador.movil.domain.reglas import filtrar_por_desde, parsear_fecha_iso
from diagramador.movil.infrastructure.models import EnvioChatMovil


def _normalizar_canal(canal: str | None) -> str:
    return "privado" if (canal or "").strip().lower() == "privado" else "grupal"


def listar_chat_movil(
    usuario,
    diagrama_id: str,
    *,
    canal: str = "grupal",
    desde: str | None = None,
) -> dict:
    corte = parsear_fecha_iso(desde)
    if not colaboracion_api.puede_ver(usuario.id, diagrama_id):
        raise PermissionError("No tienes permiso para leer el chat de este diagrama.")
    canal_norm = _normalizar_canal(canal)
    datos = asistente_api.listar_chat(usuario, diagrama_id, canal=canal_norm)
    mensajes = filtrar_por_desde(datos["mensajes"], "fecha", corte)
    return {
        "diagrama_id": str(diagrama_id),
        "canal": canal_norm,
        "mensajes": mensajes,
        "participantes": datos["participantes"],
        "actualizado_en": timezone.now().isoformat(),
    }


@transaction.atomic
def enviar_chat_movil(
    usuario,
    diagrama_id: str,
    *,
    mensaje: str,
    canal: str = "grupal",
    tipo: str = "mensaje_equipo",
    id_local: str | None = None,
) -> dict:
    if not colaboracion_api.puede_ver(usuario.id, diagrama_id):
        raise PermissionError("No tienes permiso para escribir en este diagrama.")
    canal_norm = _normalizar_canal(canal)
    tipo_norm = "consulta" if (tipo or "").strip().lower() == "consulta" else "mensaje_equipo"
    recibo = None
    if id_local:
        mensaje_hash = sha256(mensaje.encode('utf-8')).hexdigest()
        recibo, creado = EnvioChatMovil.objects.get_or_create(
            usuario_id=usuario.id, diagrama_id=diagrama_id, id_local=id_local,
            defaults={"canal": canal_norm, "mensaje_hash": mensaje_hash, "tipo": tipo_norm},
        )
        if not creado:
            if (recibo.canal, recibo.mensaje_hash, recibo.tipo) != (canal_norm, mensaje_hash, tipo_norm):
                raise asistente_api.ErrorAsistenteIA("El identificador de envío ya pertenece a otro mensaje.")
            return recibo.respuesta
    res = asistente_api.enviar_mensaje_chat(
        usuario, diagrama_id, mensaje, tipo=tipo_norm, canal=canal_norm
    )
    salida = {
        "diagrama_id": str(diagrama_id),
        "canal": res.get("canal", canal_norm),
        "modo": res.get("modo", "equipo"),
        "respuesta": res.get("respuesta", ""),
        "motor": res.get("motor", ""),
        "mensaje_usuario_id": res.get("mensaje_usuario_id"),
        "mensaje_ia_id": res.get("mensaje_ia_id"),
        "solicitud_id": res.get("solicitud_id"),
        "acciones": list(res.get("acciones") or []),
        "actualizado_en": timezone.now().isoformat(),
    }
    if recibo is not None:
        recibo.respuesta = salida
        recibo.save(update_fields=["respuesta"])
    return salida


def confirmar_chat_movil(
    usuario,
    diagrama_id: str,
    *,
    solicitud_id: str,
    decision: str,
) -> dict:
    if not colaboracion_api.puede_ver(usuario.id, diagrama_id):
        raise PermissionError("No tienes acceso a este diagrama.")
    res = asistente_api.confirmar_solicitud_ia(usuario, diagrama_id, solicitud_id, decision)
    return {
        "ok": bool(res.get("ok", True)),
        "estado": str(res.get("estado", "")),
        "revision": res.get("revision"),
        "resumenes": list(res.get("resumenes") or []),
        "actualizado_en": timezone.now().isoformat(),
    }
