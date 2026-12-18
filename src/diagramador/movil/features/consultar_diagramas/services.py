"""Servicios de lectura móvil de diagramas, SVG, validación QA y versiones con filtro ?desde=."""
from __future__ import annotations

from django.utils import timezone

from diagramador.autenticacion import api as auth_api
from diagramador.colaboracion import api as colaboracion_api
from diagramador.diagramas import api as diagramas_api
from diagramador.movil.domain.reglas import filtrar_por_desde, parsear_fecha_iso


def listar_diagramas_movil(usuario, *, desde: str | None = None) -> dict:
    corte = parsear_fecha_iso(desde)
    compartidos = colaboracion_api.listar_diagramas_compartidos(usuario.id)
    crudos = diagramas_api.listar_diagramas_de_usuario(usuario.id, compartidos)
    propietarios = auth_api.listar_datos_publicos(d["propietario_id"] for d in crudos)
    enriquecidos = [
        {**d, "propietario": propietarios.get(d["propietario_id"], {}).get("nombre", ""),
         "rol": colaboracion_api.rol_de(usuario.id, d["id"]) or "lector"}
        for d in crudos
    ]
    filtrados = filtrar_por_desde(enriquecidos, "fecha_actualizacion", corte)
    return {
        "diagramas": filtrados,
        "total": len(filtrados),
        "actualizado_en": timezone.now().isoformat(),
    }


def obtener_detalle_diagrama_movil(usuario, diagrama_id: str) -> dict:
    if not colaboracion_api.puede_ver(usuario.id, diagrama_id):
        raise PermissionError("No tienes permiso para acceder a este diagrama.")
    resumen = diagramas_api.obtener_diagrama_resumen(diagrama_id)
    if not resumen:
        raise PermissionError("No tienes permiso para acceder a este diagrama.")
    rol = colaboracion_api.rol_de(usuario.id, diagrama_id) or "lector"
    validacion = diagramas_api.validar_modelo_actual(diagrama_id)
    svg = diagramas_api.obtener_svg_diagrama(diagrama_id)
    miembros = colaboracion_api.listar_miembros_diagrama(diagrama_id)
    nombres = auth_api.listar_datos_publicos(m["usuario_id"] for m in miembros)
    return {
        "diagrama": {**resumen, "rol": rol, "propietario": nombres.get(resumen["propietario_id"], {}).get("nombre", "")},
        "miembros": [{**m, "nombre": nombres.get(m["usuario_id"], {}).get("nombre", "Usuario")} for m in miembros],
        "puede_editar": colaboracion_api.puede_editar(usuario.id, diagrama_id),
        "puntaje_qa": int(validacion.get("puntaje", 100)),
        "hallazgos_qa": list(validacion.get("hallazgos") or []),
        "svg": svg,
        "modelo": diagramas_api.obtener_modelo(diagrama_id),
        "actualizado_en": timezone.now().isoformat(),
    }


def listar_versiones_movil(usuario, diagrama_id: str, *, desde: str | None = None) -> dict:
    corte = parsear_fecha_iso(desde)
    if not colaboracion_api.puede_ver(usuario.id, diagrama_id):
        raise PermissionError("No tienes permiso para ver las versiones de este diagrama.")
    versiones = diagramas_api.listar_versiones(usuario, diagrama_id)
    filtradas = filtrar_por_desde(versiones, "fecha_creacion", corte)
    return {
        "diagrama_id": str(diagrama_id),
        "versiones": filtradas,
        "total": len(filtradas),
        "actualizado_en": timezone.now().isoformat(),
    }


def comparar_version_movil(usuario, diagrama_id: str, version_id: str) -> dict:
    if not colaboracion_api.puede_ver(usuario.id, diagrama_id):
        raise PermissionError("No tienes permiso para ver las versiones de este diagrama.")
    return diagramas_api.comparar_version_actual(usuario, diagrama_id, version_id)
