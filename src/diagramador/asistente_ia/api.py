"""API pública de asistente_ia (PAQ-04)."""
from __future__ import annotations

from diagramador.asistente_ia import contenedor
from diagramador.asistente_ia.domain.contratos import ContextoConversacionIA
from diagramador.asistente_ia.domain.errores import ImagenInvalida
from diagramador.asistente_ia.domain.politica_acciones import filtrar_y_validar_acciones


def estado_salud() -> dict:
    return contenedor.estado_salud_ia()


def extraer_operaciones_desde_imagen(imagen_bytes: bytes, mime: str = "image/png") -> dict:
    """Extrae operaciones UML desde una foto o captura de cámara para crear un nuevo proyecto."""
    modelo_vacio = {"esquema_version": 2, "clases": [], "relaciones": [], "notas": []}
    try:
        resultado = contenedor.obtener_extractor_vision().extraer_desde_imagen(
            imagen_bytes, mime or "image/png", modelo_vacio
        )
    except ImagenInvalida as exc:
        return {"error": str(exc), "operaciones": []}
    acciones_validas, advertencias = filtrar_y_validar_acciones(resultado.acciones, modelo_vacio, limite=300)
    return {
        "motor": resultado.motor,
        "respuesta": resultado.respuesta,
        "operaciones": [a.a_operacion_diagrama() for a in acciones_validas],
        "advertencias": advertencias,
    }


def registrar_revision_desde_imagen(usuario, diagrama_id, extraido: dict, clases: int, relaciones: int) -> None:
    from diagramador.asistente_ia.features.imagen_a_diagrama.services import registrar_revision_imagen

    registrar_revision_imagen(usuario, diagrama_id, extraido, clases, relaciones)


def generar_operaciones_desde_texto(
    descripcion: str,
    *,
    titulo: str = "Nuevo proyecto",
    usuario_nombre: str = "Equipo",
) -> dict:
    """Genera operaciones UML iniciales a partir de una descripción en texto o voz."""
    modelo_vacio = {"esquema_version": 2, "clases": [], "relaciones": [], "notas": []}
    ctx = ContextoConversacionIA(
        diagrama_id="nuevo-proyecto",
        titulo_diagrama=titulo or "Nuevo proyecto",
        usuario_nombre=usuario_nombre or "Equipo",
        mensaje_usuario=descripcion,
        modelo=modelo_vacio,
    )
    resultado = contenedor.obtener_proveedor_ia().generar_respuesta(ctx)
    acciones_validas, advertencias = filtrar_y_validar_acciones(resultado.acciones, modelo_vacio)
    return {
        "motor": resultado.motor,
        "respuesta": resultado.respuesta,
        "operaciones": [a.a_operacion_diagrama() for a in acciones_validas],
        "advertencias": advertencias,
    }
