"""Rutas móviles de chat: GET/POST /diagramas/{id}/chat y POST /diagramas/{id}/chat/confirmar."""
from __future__ import annotations

from uuid import UUID

from ninja import Router, Status

from diagramador.asistente_ia import api as asistente_api
from diagramador.movil.domain.contratos import (
    ConfirmarChatEntrada,
    ConfirmarChatSalida,
    EnviarChatEntrada,
    EnviarChatSalida,
    ErrorSalida,
    ListaChatSalida,
)
from diagramador.movil.domain.errores import ParametroMovilInvalido
from diagramador.movil.features.chat_equipo import services

router = Router(tags=["Chat e IA"])


@router.get("/diagramas/{diagrama_id}/chat", response={200: ListaChatSalida, 400: ErrorSalida, 403: ErrorSalida})
def listar_chat(request, diagrama_id: UUID, canal: str = "grupal", desde: str | None = None):
    try:
        return Status(200, services.listar_chat_movil(request.auth, str(diagrama_id), canal=canal, desde=desde))
    except ParametroMovilInvalido as exc:
        return Status(400, {"detalle": str(exc)})
    except (PermissionError, asistente_api.PermisoIADenegado) as exc:
        return Status(403, {"detalle": str(exc)})


@router.post("/diagramas/{diagrama_id}/chat", response={200: EnviarChatSalida, 400: ErrorSalida, 403: ErrorSalida})
def enviar_chat(request, diagrama_id: UUID, payload: EnviarChatEntrada):
    try:
        return Status(
            200,
            services.enviar_chat_movil(
                request.auth,
                str(diagrama_id),
                mensaje=payload.mensaje,
                canal=payload.canal,
                tipo=payload.tipo,
                id_local=payload.id_local,
            ),
        )
    except (PermissionError, asistente_api.PermisoIADenegado) as exc:
        return Status(403, {"detalle": str(exc)})
    except asistente_api.ErrorAsistenteIA as exc:
        return Status(400, {"detalle": str(exc)})


@router.post("/diagramas/{diagrama_id}/chat/confirmar", response={200: ConfirmarChatSalida, 400: ErrorSalida, 403: ErrorSalida})
def confirmar_chat(request, diagrama_id: UUID, payload: ConfirmarChatEntrada):
    try:
        return Status(
            200,
            services.confirmar_chat_movil(
                request.auth,
                str(diagrama_id),
                solicitud_id=payload.solicitud_id,
                decision=payload.decision,
            ),
        )
    except (PermissionError, asistente_api.PermisoIADenegado) as exc:
        return Status(403, {"detalle": str(exc)})
    except (asistente_api.SolicitudAccionInvalida, asistente_api.ErrorAsistenteIA) as exc:
        return Status(400, {"detalle": str(exc)})
