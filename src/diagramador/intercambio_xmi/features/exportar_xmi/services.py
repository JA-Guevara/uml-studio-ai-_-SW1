"""Servicio de exportación XMI 1.1 compatible con Enterprise Architect."""
from __future__ import annotations

from diagramador.colaboracion import api as colaboracion_api
from diagramador.diagramas import api as diagramas_api
from diagramador.intercambio_xmi.domain.errores import PermisoXMIDenegado, XMIMalFormado
from diagramador.intercambio_xmi.infrastructure.xml_lxml import exportar_a_xmi_ea


def exportar_diagrama_xmi(usuario, diagrama_id) -> tuple[str, str]:
    resumen = diagramas_api.obtener_diagrama_resumen(diagrama_id)
    if not resumen:
        raise PermisoXMIDenegado("El diagrama solicitado no existe.")
    if not colaboracion_api.puede_ver(usuario.id, diagrama_id):
        raise PermisoXMIDenegado("No tienes acceso a este diagrama.")
    modelo = diagramas_api.obtener_modelo(diagrama_id)
    try:
        xml = exportar_a_xmi_ea(modelo, titulo=resumen["titulo"], diagrama_id=str(diagrama_id))
    except (ValueError, TypeError, OverflowError) as exc:
        raise XMIMalFormado("No se pudo exportar: revisa los textos, tipos y coordenadas del modelo UML.") from exc
    return xml, f"{resumen['slug']}.xmi"
