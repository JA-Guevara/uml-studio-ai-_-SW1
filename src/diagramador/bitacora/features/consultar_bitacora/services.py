"""Servicio de consulta filtrable de la bitácora de un diagrama."""
from __future__ import annotations

from diagramador.bitacora import api as bitacora_api
from diagramador.colaboracion import api as colaboracion_api
from diagramador.diagramas import api as diagramas_api


class PermisoBitacoraDenegado(Exception):
    pass


def consultar_bitacora_diagrama(
    usuario,
    diagrama_id,
    *,
    filtro_origen: str = "",
    filtro_usuario: str = "",
) -> dict:
    diagrama = diagramas_api.obtener_diagrama_resumen(diagrama_id)
    if not diagrama:
        raise PermisoBitacoraDenegado("El diagrama solicitado no existe.")
    if not colaboracion_api.puede_ver(usuario.id, diagrama_id):
        raise PermisoBitacoraDenegado("No tienes acceso a la bitácora de este diagrama.")

    datos = bitacora_api.actividad_reciente_diagrama(diagrama_id, limite=120)
    eventos = datos["eventos"]
    if filtro_origen:
        eventos = [e for e in eventos if e.get("origen") == filtro_origen]
    if filtro_usuario:
        eventos = [e for e in eventos if str(e.get("usuario_id") or "") == filtro_usuario]

    return {
        "diagrama": diagrama,
        "fuente": datos["fuente"],
        "eventos": eventos,
        "aportes": datos["aportes_por_usuario"],
        "filtro_origen": filtro_origen,
        "filtro_usuario": filtro_usuario,
    }


def consultar_bitacora_sistema(
    usuario,
    *,
    filtro_diagrama: str = "",
    filtro_origen: str = "",
) -> dict:
    compartidos = colaboracion_api.listar_diagramas_compartidos(usuario.id)
    diagramas = diagramas_api.listar_diagramas_de_usuario(usuario.id, compartidos)
    mapa_diagramas = {d["id"]: d for d in diagramas}
    if filtro_diagrama and filtro_diagrama not in mapa_diagramas and not usuario.is_superuser:
        filtro_diagrama = ""

    datos = bitacora_api.actividad_global_diagramas(
        mapa_diagramas,
        incluir_todos=bool(getattr(usuario, "is_superuser", False)),
        filtro_diagrama=filtro_diagrama,
        filtro_origen=filtro_origen,
    )
    return {
        "diagramas": diagramas,
        "eventos": datos["eventos"],
        "aportes": datos["aportes_por_usuario"],
        "filtro_diagrama": filtro_diagrama,
        "filtro_origen": filtro_origen,
        "es_admin": bool(getattr(usuario, "is_superuser", False)),
    }
