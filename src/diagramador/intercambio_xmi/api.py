"""API pública de intercambio_xmi (PAQ-05)."""
from __future__ import annotations

from diagramador.intercambio_xmi.infrastructure.xml_lxml import (
    exportar_a_xmi_ea,
    importar_desde_xmi,
)


def exportar_modelo_xmi(modelo: dict, titulo: str = "Diagrama UML") -> str:
    return exportar_a_xmi_ea(modelo, titulo=titulo)


def importar_modelo_xmi(contenido_bytes: bytes, nombre_archivo: str = "modelo.xmi") -> dict:
    res = importar_desde_xmi(contenido_bytes, nombre_archivo=nombre_archivo)
    return {
        "titulo": res.titulo,
        "modelo": res.modelo,
        "total_clases": res.total_clases,
        "total_relaciones": res.total_relaciones,
        "total_notas": res.total_notas,
        "advertencias": res.advertencias,
    }
