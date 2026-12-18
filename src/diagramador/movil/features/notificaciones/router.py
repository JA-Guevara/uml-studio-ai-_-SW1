"""Rutas móviles de notificaciones e invitaciones."""
from __future__ import annotations

from uuid import UUID

from ninja import Router, Status

from diagramador.colaboracion import api as colaboracion_api
from diagramador.movil.domain.contratos import (
    BandejaMovilSalida,
    ErrorSalida,
    MensajeOkSalida,
    ResponderInvitacionEntrada,
)
from diagramador.movil.domain.errores import ParametroMovilInvalido
from diagramador.movil.features.notificaciones import services

router = Router(tags=["Notificaciones"])


@router.get("/notificaciones", response={200: BandejaMovilSalida, 400: ErrorSalida})
def listar_notificaciones(request, desde: str | None = None):
    try:
        return Status(200, services.listar_notificaciones_movil(request.auth, desde=desde))
    except ParametroMovilInvalido as exc:
        return Status(400, {"detalle": str(exc)})


@router.post("/notificaciones/{notificacion_id}/leer", response={200: MensajeOkSalida, 404: ErrorSalida})
def marcar_leida(request, notificacion_id: UUID):
    res = services.marcar_leida_movil(request.auth, str(notificacion_id))
    if res is None:
        return Status(404, {"detalle": "Notificación no encontrada."})
    return Status(200, res)


@router.post("/invitaciones/{invitacion_id}/responder", response={200: MensajeOkSalida, 400: ErrorSalida})
def responder_invitacion(request, invitacion_id: UUID, payload: ResponderInvitacionEntrada):
    try:
        return Status(
            200,
            services.responder_invitacion_movil(request.auth, str(invitacion_id), decision=payload.decision),
        )
    except colaboracion_api.InvitacionInvalida as exc:
        return Status(400, {"detalle": str(exc)})
