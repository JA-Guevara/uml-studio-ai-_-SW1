"""Ensamblado de la API REST móvil v1 (Django Ninja · Swagger en /api/movil/v1/docs)."""
from __future__ import annotations

from ninja import NinjaAPI

from diagramador.movil.features.chat_equipo.router import router as chat_router
from diagramador.movil.features.consultar_actividad.router import router as actividad_router
from diagramador.movil.features.consultar_diagramas.router import router as diagramas_router
from diagramador.movil.features.iniciar_sesion.router import router as sesion_router
from diagramador.movil.features.notificaciones.router import router as notificaciones_router
from diagramador.movil.infrastructure.autenticacion_token import AutenticacionBearerMovil

movil_api = NinjaAPI(
    title="Diagramador UML 2.5 · API Móvil",
    version="1.0.0",
    description=(
        "API REST versionada con Bearer Token (SHA-256) y sincronización incremental (?desde=) "
        "para la aplicación móvil Flutter compañera del Diagramador UML."
    ),
    auth=AutenticacionBearerMovil(),
    urls_namespace="movil_v1",
)

movil_api.add_router("", sesion_router)
movil_api.add_router("", diagramas_router)
movil_api.add_router("", actividad_router)
movil_api.add_router("", chat_router)
movil_api.add_router("", notificaciones_router)
