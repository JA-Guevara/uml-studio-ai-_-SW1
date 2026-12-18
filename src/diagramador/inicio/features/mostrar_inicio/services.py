"""Servicios de la página de inicio y dashboard activo."""
from __future__ import annotations

from diagramador.asistente_ia import api as ia_api
from diagramador.colaboracion import api as colaboracion_api
from diagramador.diagramas import api as diagramas_api


def obtener_resumen_espacio_trabajo(usuario) -> dict:
    compartidos = colaboracion_api.listar_diagramas_compartidos(usuario.id)
    diagramas = diagramas_api.listar_diagramas_de_usuario(usuario.id, compartidos)
    pendientes = colaboracion_api.contar_invitaciones_pendientes(usuario)
    no_leidas = colaboracion_api.contar_notificaciones_no_leidas(usuario)
    salud_ia = ia_api.estado_salud()
    return {
        "diagramas_recientes": diagramas[:6],
        "total_diagramas": len(diagramas),
        "invitaciones_pendientes": pendientes,
        "notificaciones_no_leidas": no_leidas,
        "salud_ia": salud_ia,
    }
