"""Ruta móvil de bitácora: GET /diagramas/{id}/actividad."""
from __future__ import annotations

from uuid import UUID

from ninja import Router, Status

from diagramador.movil.domain.contratos import ErrorSalida, ListaActividadSalida
from diagramador.movil.domain.errores import ParametroMovilInvalido
from diagramador.movil.features.consultar_actividad import services

router = Router(tags=["Actividad"])


@router.get("/diagramas/{diagrama_id}/actividad", response={200: ListaActividadSalida, 400: ErrorSalida, 403: ErrorSalida})
def listar_actividad(request, diagrama_id: UUID, desde: str | None = None, limite: int = 50):
    try:
        return Status(
            200,
            services.listar_actividad_movil(request.auth, str(diagrama_id), desde=desde, limite=limite),
        )
    except ParametroMovilInvalido as exc:
        return Status(400, {"detalle": str(exc)})
    except PermissionError as exc:
        return Status(403, {"detalle": str(exc)})
