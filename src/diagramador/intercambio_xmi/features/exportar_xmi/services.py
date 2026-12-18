"""Servicio de exportación XMI 1.1 y XMI 2.1 compatible con Enterprise Architect."""
from __future__ import annotations

from diagramador.colaboracion import api as colaboracion_api
from diagramador.diagramas import api as diagramas_api
from diagramador.intercambio_xmi.domain.errores import PermisoXMIDenegado, XMIMalFormado
from diagramador.intercambio_xmi.infrastructure.xml_lxml import exportar_a_xmi


def normalizar_formato_xmi(formato: str | None) -> str:
    return "2.1" if (formato or "").strip().lower() in {"2.1", "2.5", "xmi21"} else "1.1"


def exportar_diagrama_xmi(usuario, diagrama_id, *, formato: str = "1.1") -> tuple[str, str]:
    resumen = diagramas_api.obtener_diagrama_resumen(diagrama_id)
    if not resumen:
        raise PermisoXMIDenegado("El diagrama solicitado no existe.")
    if not colaboracion_api.puede_ver(usuario.id, diagrama_id):
        raise PermisoXMIDenegado("No tienes acceso a este diagrama.")
    modelo = diagramas_api.obtener_modelo(diagrama_id)
    formato_norm = normalizar_formato_xmi(formato)
    try:
        xml = exportar_a_xmi(
            modelo,
            titulo=resumen["titulo"],
            diagrama_id=str(diagrama_id),
            formato=formato_norm,
        )
    except (ValueError, TypeError, OverflowError) as exc:
        raise XMIMalFormado("No se pudo exportar: revisa los textos, tipos y coordenadas del modelo UML.") from exc
    sufijo = "_uml25.xmi" if formato_norm == "2.1" else ".xmi"
    return xml, f"{resumen['slug']}{sufijo}"
