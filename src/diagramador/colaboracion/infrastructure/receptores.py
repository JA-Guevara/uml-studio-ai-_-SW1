"""Receptores de señales de `diagramas.api` para difundir cambios por Channels y notificar."""
from __future__ import annotations

import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction

from diagramador.colaboracion.infrastructure.models import ColaboradorDiagrama, Notificacion
from diagramador.colaboracion.infrastructure.notificaciones_ws import emitir_notificacion_ws
from diagramador.colaboracion.infrastructure.web_push import enviar_push_usuario
from diagramador.diagramas import api as diagramas_api

logger = logging.getLogger(__name__)


def _nombre_grupo_diagrama(diagrama_id) -> str:
    return f"diagrama_{str(diagrama_id).replace('-', '')}"


def _difundir_actualizacion(
    diagrama_id: str,
    usuario_id: str | None,
    revision: int | None,
    resumen: str,
    modelo: dict | None,
) -> None:
    try:
        capa = get_channel_layer()
        if capa is None:
            return
        async_to_sync(capa.group_send)(
            _nombre_grupo_diagrama(diagrama_id),
            {
                "type": "diagrama.actualizado",
                "usuario_id": str(usuario_id) if usuario_id else "",
                "revision": revision or 1,
                "resumen": resumen,
                "modelo": modelo,
            },
        )
    except Exception as exc:
        logger.debug("No se pudo difundir actualización WS para %s: %s", diagrama_id, exc)


def _al_modificar_diagrama(sender, **kwargs) -> None:
    diagrama_id = kwargs.get("diagrama_id")
    if not diagrama_id:
        return
    transaction.on_commit(lambda: _difundir_actualizacion(
        diagrama_id=str(diagrama_id),
        usuario_id=kwargs.get("usuario_id"),
        revision=kwargs.get("revision"),
        resumen=kwargs.get("resumen") or "Diagrama actualizado",
        modelo=kwargs.get("modelo"),
    ))


def _al_guardar_o_restaurar_version(sender, **kwargs) -> None:
    diagrama_id = kwargs.get("diagrama_id")
    autor_id = kwargs.get("usuario_id")
    if not diagrama_id:
        return

    resumen_diag = diagramas_api.obtener_diagrama_resumen(diagrama_id)
    if not resumen_diag:
        return

    numero = kwargs.get("numero")
    etiqueta = kwargs.get("etiqueta") or (f"v{numero}" if numero else "versión")
    es_restauracion = "version_origen" in kwargs or sender is None
    titulo = (
        f"Versión restaurada en «{resumen_diag['titulo']}»"
        if es_restauracion
        else f"Nueva versión ({etiqueta}) en «{resumen_diag['titulo']}»"
    )
    cuerpo = kwargs.get("mensaje") or f"Se registró la versión {etiqueta}."
    enlace = f"/diagramas/versiones/{resumen_diag['id']}/"

    destinatarios = set(
        str(uid)
        for uid in ColaboradorDiagrama.objects.filter(diagrama_id=diagrama_id).values_list(
            "usuario_id", flat=True
        )
    )
    destinatarios.add(str(resumen_diag["propietario_id"]))
    if autor_id:
        destinatarios.discard(str(autor_id))

    for uid in destinatarios:
        Notificacion.objects.create(
            usuario_id=uid,
            diagrama_id=diagrama_id,
            tipo=Notificacion.TIPO_CAMBIO,
            titulo=titulo[:160],
            cuerpo=cuerpo,
            enlace=enlace,
        )
        emitir_notificacion_ws(uid, titulo=titulo, cuerpo=cuerpo, enlace=enlace, tipo=Notificacion.TIPO_CAMBIO)
        enviar_push_usuario(uid, titulo, cuerpo, enlace)

    if kwargs.get("modelo"):
        transaction.on_commit(lambda: _difundir_actualizacion(
            diagrama_id=str(diagrama_id),
            usuario_id=autor_id,
            revision=resumen_diag["revision"],
            resumen=titulo,
            modelo=kwargs.get("modelo"),
        ))


def conectar_receptores() -> None:
    diagramas_api.diagrama_modificado.connect(
        _al_modificar_diagrama, dispatch_uid="colaboracion_al_modificar_diagrama"
    )
    diagramas_api.version_guardada.connect(
        _al_guardar_o_restaurar_version, dispatch_uid="colaboracion_al_guardar_version"
    )
    diagramas_api.version_restaurada.connect(
        _al_guardar_o_restaurar_version, dispatch_uid="colaboracion_al_restaurar_version"
    )
