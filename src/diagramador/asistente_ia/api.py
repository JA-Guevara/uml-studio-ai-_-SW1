"""API pública de asistente_ia (PAQ-04)."""
from __future__ import annotations

from diagramador.asistente_ia import contenedor
from diagramador.asistente_ia.domain.contratos import ContextoConversacionIA
from diagramador.asistente_ia.domain.errores import (
    ErrorAsistenteIA,
    ImagenInvalida,
    PermisoIADenegado,
    SolicitudAccionInvalida,
)
from diagramador.asistente_ia.domain.politica_acciones import filtrar_y_validar_acciones


def estado_salud() -> dict:
    return contenedor.estado_salud_ia()


def obtener_telemetria_ia() -> dict:
    """Devuelve métricas de uso IA híbrida (Ollama local vs Gemini) y cobertura pgvector."""
    from diagramador.asistente_ia.infrastructure import rag

    return rag.resumen_telemetria_ia()


def reindexar_pgvector() -> dict:
    """Recalcula y sincroniza vectores nativos pgvector en toda la base de conocimiento."""
    from diagramador.asistente_ia.infrastructure import rag

    return rag.reindexar_base_pgvector()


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


def listar_chat(usuario, diagrama_id, *, canal: str = "grupal") -> dict:
    """Lista historial y participantes del chat de un diagrama respetando canal privado/grupal."""
    from diagramador.asistente_ia.features.conversar_asistente import services as chat_services

    return {
        "mensajes": chat_services.listar_historial_chat(usuario, diagrama_id, canal=canal),
        "participantes": chat_services.listar_participantes_chat(usuario, diagrama_id),
    }


def enviar_mensaje_chat(
    usuario,
    diagrama_id,
    texto: str,
    *,
    tipo: str = "mensaje_equipo",
    canal: str = "grupal",
) -> dict:
    """Procesa un mensaje (equipo o @IA) y difunde por WebSocket si corresponde al canal grupal."""
    from diagramador.asistente_ia.features.conversar_asistente import services as chat_services

    resultado = chat_services.procesar_mensaje_chat(
        usuario, diagrama_id, texto, tipo=tipo, canal=canal
    )
    from django.db import transaction

    transaction.on_commit(lambda: chat_services.publicar_resultado_chat(diagrama_id, resultado))
    return resultado


def confirmar_solicitud_ia(usuario, diagrama_id, solicitud_id: str, decision: str) -> dict:
    """Confirma o rechaza una propuesta de cambios IA sobre un diagrama."""
    from diagramador.asistente_ia.features.confirmar_acciones.services import resolver_solicitud

    return resolver_solicitud(usuario, diagrama_id, solicitud_id, decision)


__all__ = [
    "ErrorAsistenteIA",
    "ImagenInvalida",
    "PermisoIADenegado",
    "SolicitudAccionInvalida",
    "confirmar_solicitud_ia",
    "enviar_mensaje_chat",
    "estado_salud",
    "extraer_operaciones_desde_imagen",
    "generar_operaciones_desde_texto",
    "listar_chat",
    "obtener_telemetria_ia",
    "registrar_revision_desde_imagen",
    "reindexar_pgvector",
]
