"""Receptores pasivos de bitácora: escuchan señales públicas de diagramas y colaboracion."""
from __future__ import annotations

import logging

from diagramador.bitacora.domain.reglas import (
    etiqueta_accion,
    normalizar_accion,
    normalizar_origen,
)
from diagramador.bitacora.infrastructure.models import EventoBitacora
from diagramador.bitacora.infrastructure.redis_streams import publicar_en_stream
from diagramador.colaboracion import api as colaboracion_api
from diagramador.diagramas import api as diagramas_api

logger = logging.getLogger(__name__)


def registrar_evento(
    *,
    diagrama_id: str,
    usuario_id: str | None,
    origen: str,
    accion: str,
    resumen: str,
    metadatos: dict | None = None,
) -> EventoBitacora | None:
    if not diagrama_id:
        return None
    origen_limpio = normalizar_origen(origen)
    accion_limpia = normalizar_accion(accion)
    resumen_limpio = (resumen or etiqueta_accion(accion_limpia))[:260]
    try:
        ev = EventoBitacora.objects.create(
            diagrama_id=diagrama_id,
            usuario_id=usuario_id or None,
            origen=origen_limpio,
            accion=accion_limpia,
            resumen=resumen_limpio,
            metadatos=metadatos or {},
        )
        publicar_en_stream(
            evento_id=str(ev.id),
            diagrama_id=str(diagrama_id),
            usuario_id=str(usuario_id) if usuario_id else None,
            origen=origen_limpio,
            accion=accion_limpia,
            resumen=resumen_limpio,
            fecha_iso=ev.fecha.isoformat(),
            metadatos=metadatos,
        )
        return ev
    except Exception as exc:
        logger.debug("No se pudo registrar evento de bitácora: %s", exc)
        return None


def _al_crear_diagrama(sender, **kwargs) -> None:
    registrar_evento(
        diagrama_id=kwargs.get("diagrama_id"),
        usuario_id=kwargs.get("usuario_id"),
        origen="ui",
        accion="CREAR_DIAGRAMA",
        resumen=f"Creó el diagrama «{kwargs.get('titulo', '')}»",
        metadatos={"titulo": kwargs.get("titulo", "")},
    )


def _al_modificar_diagrama(sender, **kwargs) -> None:
    registrar_evento(
        diagrama_id=kwargs.get("diagrama_id"),
        usuario_id=kwargs.get("usuario_id"),
        origen=kwargs.get("origen") or "ui",
        accion=kwargs.get("accion") or "ACTUALIZAR_LIENZO",
        resumen=kwargs.get("resumen") or "Actualizó el diagrama UML",
        metadatos=kwargs.get("metadatos") or {"revision": kwargs.get("revision")},
    )


def _al_guardar_version(sender, **kwargs) -> None:
    etiqueta = kwargs.get("etiqueta") or f"v{kwargs.get('numero', '?')}"
    registrar_evento(
        diagrama_id=kwargs.get("diagrama_id"),
        usuario_id=kwargs.get("usuario_id"),
        origen="ui",
        accion="GUARDAR_VERSION",
        resumen=f"Guardó la versión {etiqueta}: {kwargs.get('mensaje', '')}".strip(": "),
        metadatos={"numero": kwargs.get("numero"), "etiqueta": etiqueta},
    )


def _al_restaurar_version(sender, **kwargs) -> None:
    registrar_evento(
        diagrama_id=kwargs.get("diagrama_id"),
        usuario_id=kwargs.get("usuario_id"),
        origen="ui",
        accion="RESTAURAR_VERSION",
        resumen=f"Restauró la versión v{kwargs.get('version_origen', '?')}",
        metadatos={"version_origen": kwargs.get("version_origen")},
    )


def _al_evento_colaboracion(sender, **kwargs) -> None:
    registrar_evento(
        diagrama_id=kwargs.get("diagrama_id"),
        usuario_id=kwargs.get("usuario_id"),
        origen="colaboracion",
        accion=kwargs.get("accion") or "COLABORACION",
        resumen=kwargs.get("resumen") or "Evento de colaboración",
        metadatos=kwargs.get("metadatos") or {},
    )


def conectar_receptores() -> None:
    diagramas_api.diagrama_creado.connect(
        _al_crear_diagrama, dispatch_uid="bitacora_al_crear_diagrama"
    )
    diagramas_api.diagrama_modificado.connect(
        _al_modificar_diagrama, dispatch_uid="bitacora_al_modificar_diagrama"
    )
    diagramas_api.version_guardada.connect(
        _al_guardar_version, dispatch_uid="bitacora_al_guardar_version"
    )
    diagramas_api.version_restaurada.connect(
        _al_restaurar_version, dispatch_uid="bitacora_al_restaurar_version"
    )
    colaboracion_api.evento_colaboracion.connect(
        _al_evento_colaboracion, dispatch_uid="bitacora_al_evento_colaboracion"
    )
