"""Servicio de importación XMI -> creación o reemplazo de diagrama UML."""
from __future__ import annotations

from diagramador.colaboracion import api as colaboracion_api
from diagramador.diagramas import api as diagramas_api
from diagramador.intercambio_xmi.domain.errores import PermisoXMIDenegado
from diagramador.intercambio_xmi.domain.mapeo_uml_xmi import fusionar_modelos_xmi
from diagramador.intercambio_xmi.infrastructure.xml_lxml import importar_desde_xmi


def listar_diagramas_editables(usuario) -> list[dict]:
    compartidos = colaboracion_api.listar_diagramas_compartidos(usuario.id)
    return [
        d
        for d in diagramas_api.listar_diagramas_de_usuario(usuario.id, compartidos)
        if colaboracion_api.puede_editar(usuario.id, d["id"])
    ]


def importar_archivo_xmi(
    usuario,
    *,
    contenido_bytes: bytes,
    nombre_archivo: str,
    titulo_override: str = "",
    diagrama_destino_id: str = "",
    modo_destino: str = "reemplazar",
) -> dict:
    resultado = importar_desde_xmi(contenido_bytes, nombre_archivo=nombre_archivo)
    titulo = (titulo_override or "").strip() or resultado.titulo

    if diagrama_destino_id:
        resumen = diagramas_api.obtener_diagrama_resumen(diagrama_destino_id)
        if not resumen or not colaboracion_api.puede_editar(usuario.id, diagrama_destino_id):
            raise PermisoXMIDenegado("No tienes permiso para modificar el diagrama indicado.")
        modo = "fusionar" if (modo_destino or "").strip().lower() == "fusionar" else "reemplazar"
        if modo == "fusionar":
            modelo_actual = diagramas_api.obtener_modelo(diagrama_destino_id)
            modelo_objetivo, stats = fusionar_modelos_xmi(modelo_actual, resultado.modelo)
            texto_resumen = (
                f"Fusionó XMI «{nombre_archivo}» "
                f"(+{stats['clases_nuevas']} clases, +{stats['relaciones_nuevas']} relaciones)"
            )
        else:
            modelo_objetivo = resultado.modelo
            stats = None
            texto_resumen = f"Importó XMI «{nombre_archivo}» ({resultado.total_clases} clases)"
        try:
            diagramas_api.reemplazar_modelo(
                diagrama_destino_id, modelo_objetivo, usuario_id=usuario.id,
                origen="xmi", resumen=texto_resumen,
            )
        except diagramas_api.ElementoBloqueadoError as exc:
            raise PermisoXMIDenegado(str(exc)) from exc
        return {
            "diagrama": resumen,
            "modo": modo,
            "fusion": stats,
            "total_clases": len(modelo_objetivo.get("clases") or []),
            "total_relaciones": len(modelo_objetivo.get("relaciones") or []),
            "total_notas": len(modelo_objetivo.get("notas") or []),
        }

    nuevo = diagramas_api.crear_diagrama_desde_modelo(
        propietario_id=usuario.id,
        titulo=titulo,
        modelo=resultado.modelo,
        descripcion=f"Importado desde XMI ({nombre_archivo})",
    )
    return {
        "diagrama": nuevo,
        "total_clases": resultado.total_clases,
        "total_relaciones": resultado.total_relaciones,
        "total_notas": resultado.total_notas,
    }
