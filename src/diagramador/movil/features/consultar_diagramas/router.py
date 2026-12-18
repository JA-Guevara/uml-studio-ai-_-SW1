"""Rutas móviles de diagramas: /diagramas, /diagramas/{id}, /diagramas/{id}/versiones."""
from __future__ import annotations

from uuid import UUID

from ninja import Router, Status

from diagramador.diagramas import api as diagramas_api
from diagramador.movil.domain.contratos import (
    DetalleDiagramaSalida,
    ErrorSalida,
    ListaDiagramasSalida,
    ListaVersionesSalida,
    ComparacionVersionSalida,
)
from diagramador.movil.domain.errores import ParametroMovilInvalido
from diagramador.movil.features.consultar_diagramas import services

router = Router(tags=["Diagramas"])


@router.get("/diagramas", response={200: ListaDiagramasSalida, 400: ErrorSalida})
def listar_diagramas(request, desde: str | None = None):
    try:
        return Status(200, services.listar_diagramas_movil(request.auth, desde=desde))
    except ParametroMovilInvalido as exc:
        return Status(400, {"detalle": str(exc)})


@router.get("/diagramas/{diagrama_id}", response={200: DetalleDiagramaSalida, 403: ErrorSalida})
def detalle_diagrama(request, diagrama_id: UUID):
    try:
        return Status(200, services.obtener_detalle_diagrama_movil(request.auth, str(diagrama_id)))
    except (PermissionError, diagramas_api.SinPermisoDiagrama, diagramas_api.DiagramaNoEncontrado) as exc:
        return Status(403, {"detalle": str(exc)})


@router.get("/diagramas/{diagrama_id}/versiones", response={200: ListaVersionesSalida, 400: ErrorSalida, 403: ErrorSalida})
def listar_versiones(request, diagrama_id: UUID, desde: str | None = None):
    try:
        return Status(200, services.listar_versiones_movil(request.auth, str(diagrama_id), desde=desde))
    except ParametroMovilInvalido as exc:
        return Status(400, {"detalle": str(exc)})
    except (PermissionError, diagramas_api.SinPermisoDiagrama, diagramas_api.DiagramaNoEncontrado) as exc:
        return Status(403, {"detalle": str(exc)})


@router.get("/diagramas/{diagrama_id}/versiones/{version_id}/comparar", response={200: ComparacionVersionSalida, 403: ErrorSalida, 404: ErrorSalida})
def comparar_version(request, diagrama_id: UUID, version_id: UUID):
    try:
        return Status(200, services.comparar_version_movil(request.auth, str(diagrama_id), str(version_id)))
    except (PermissionError, diagramas_api.SinPermisoDiagrama) as exc:
        return Status(403, {"detalle": str(exc)})
    except (diagramas_api.VersionNoEncontrada, diagramas_api.DiagramaNoEncontrado) as exc:
        return Status(404, {"detalle": str(exc)})
