"""Contenedor de dependencias de asistente_ia (Regla 3).

ÚNICO módulo autorizado a importar los adaptadores concretos de `proveedores/`,
`voz/` y `vision/`. Construye cadenas con respaldo automático hacia `ProveedorReglas`.
"""
from __future__ import annotations

import logging

from django.conf import settings

from diagramador.asistente_ia.domain.contratos import ContextoConversacionIA, ResultadoIA
from diagramador.asistente_ia.domain.errores import (
    AudioInvalido,
    ConsultaIACancelada,
    ProveedorIANoDisponible,
)
from diagramador.asistente_ia.domain.puertos import (
    ExtractorVisionUML,
    ProgresoIA,
    ProveedorIA,
    TranscriptorVoz,
)
from diagramador.asistente_ia.infrastructure.proveedores.gemini import ProveedorGemini
from diagramador.asistente_ia.infrastructure.proveedores.embeddings import (
    EmbeddingsCompatibles,
    EmbeddingsOllama,
)
from diagramador.asistente_ia.infrastructure.proveedores.lm_studio import ProveedorLMStudio
from diagramador.asistente_ia.infrastructure.proveedores.ollama import ProveedorOllama
from diagramador.asistente_ia.infrastructure.proveedores.openai_compatible import (
    ProveedorOpenAICompatible,
)
from diagramador.asistente_ia.infrastructure.proveedores.reglas import ProveedorReglas
from diagramador.asistente_ia.infrastructure.vision.heuristica import ExtractorVisionHeuristico
from diagramador.asistente_ia.infrastructure.vision.ollama_vision import (
    ExtractorVisionMultimodal,
)
from diagramador.asistente_ia.infrastructure.voz.openai_audio import TranscriptorMultimodalIA
from diagramador.asistente_ia.infrastructure.voz.whisper import TranscriptorWhisperLocal

logger = logging.getLogger(__name__)


def obtener_embeddings(textos: list[str], motor: str | None = None) -> tuple[str, list[list[float]]] | None:
    """Mantiene separado el espacio vectorial de cada modelo y evita consultas externas en modo reglas."""
    preferido = getattr(settings, "IA_PROVEEDOR", "reglas")
    if preferido == "reglas" or not textos:
        return None
    local = EmbeddingsOllama(
        settings.OLLAMA_BASE_URL, getattr(settings, "OLLAMA_MODELO_EMBEDDING", "nomic-embed-text")
    )
    nube = None
    if settings.AI_API_KEY and settings.AI_BASE_URL:
        nube = EmbeddingsCompatibles(
            settings.AI_BASE_URL, settings.AI_API_KEY,
            getattr(settings, "AI_EMBEDDING_MODEL", "gemini-embedding-001"),
        )
    candidatos = [local, nube] if preferido in {"auto", "ollama", "lm_studio"} else [nube, local]
    for proveedor in candidatos:
        if proveedor is None or (motor and proveedor.nombre != motor):
            continue
        resultado = proveedor.generar([t[:4000] for t in textos])
        if resultado:
            return proveedor.nombre, resultado
    return None


class ProveedorEnCadena:
    """Intenta el proveedor preferido y degrada limpiamente sin romper el editor."""

    def __init__(self, cadena: list[ProveedorIA]) -> None:
        self.cadena = cadena
        self.nombre = cadena[0].nombre if cadena else "reglas"

    def disponible(self) -> bool:
        return any(p.disponible() for p in self.cadena)

    def generar_respuesta(self, contexto: ContextoConversacionIA) -> ResultadoIA:
        for proveedor in self.cadena:
            try:
                if proveedor.nombre != "reglas" and not proveedor.disponible():
                    continue
                return proveedor.generar_respuesta(contexto)
            except ProveedorIANoDisponible:
                logger.info("Proveedor %s no disponible, intentando respaldo.", proveedor.nombre)
            except Exception:
                logger.warning("Fallo inesperado en proveedor %s.", proveedor.nombre)
        return ProveedorReglas().generar_respuesta(contexto)

    def generar_respuesta_stream(self, contexto: ContextoConversacionIA, emitir: ProgresoIA) -> ResultadoIA:
        """Un intento remoto fallido nunca mezcla su borrador con el respaldo."""
        for proveedor in self.cadena:
            emitir({"evento": "reinicio", "motor": proveedor.nombre, "texto": ""})
            try:
                if proveedor.nombre != "reglas" and not proveedor.disponible():
                    continue
                incremental = getattr(proveedor, "generar_respuesta_stream", None)
                if incremental:
                    try:
                        return incremental(contexto, emitir)
                    except ConsultaIACancelada:
                        raise
                    except ProveedorIANoDisponible:
                        # Algunos servidores/modelos no permiten streaming con JSON.
                        # Conservamos la compatibilidad con la respuesta completa.
                        emitir({"evento": "reinicio", "motor": proveedor.nombre, "texto": ""})
                return proveedor.generar_respuesta(contexto)
            except ConsultaIACancelada:
                raise
            except ProveedorIANoDisponible:
                logger.info("Proveedor %s no pudo completar la solicitud incremental.", proveedor.nombre)
            except Exception:
                logger.warning("Falló el intento incremental de %s; continuando con respaldo.", proveedor.nombre)
        emitir({"evento": "reinicio", "motor": "reglas", "texto": ""})
        return ProveedorReglas().generar_respuesta(contexto)


class TranscriptorEnCadena:
    """Intenta Whisper local si responde; si no, usa el endpoint multimodal AI_TRANSCRIPTION_MODEL."""

    def __init__(self, cadena: list[TranscriptorVoz]) -> None:
        self.cadena = cadena
        self.nombre = cadena[0].nombre if cadena else "transcripcion"

    def disponible(self) -> bool:
        return any(t.disponible() for t in self.cadena)

    def transcribir(self, audio_bytes: bytes, nombre_archivo: str, mime: str) -> str:
        ultimo_error: Exception | None = None
        for transcriptor in self.cadena:
            if not transcriptor.disponible():
                continue
            try:
                return transcriptor.transcribir(audio_bytes, nombre_archivo, mime)
            except AudioInvalido as exc:
                ultimo_error = exc
        raise AudioInvalido(str(ultimo_error or "Ningún servicio de transcripción está disponible."))


class ExtractorVisionEnCadena:
    def __init__(self, primario: ExtractorVisionUML, respaldo: ExtractorVisionUML) -> None:
        self.primario = primario
        self.respaldo = respaldo
        self.nombre = primario.nombre

    def disponible(self) -> bool:
        return self.primario.disponible()

    def extraer_desde_imagen(
        self, imagen_bytes: bytes, mime: str, modelo_actual: dict
    ) -> ResultadoIA:
        if self.primario.disponible():
            return self.primario.extraer_desde_imagen(imagen_bytes, mime, modelo_actual)
        return self.respaldo.extraer_desde_imagen(imagen_bytes, mime, modelo_actual)


def obtener_proveedor_ia() -> ProveedorIA:
    preferido = getattr(settings, "IA_PROVEEDOR", "auto").strip().lower()
    openai_comp = ProveedorOpenAICompatible()
    ollama = ProveedorOllama()
    lm_studio = ProveedorLMStudio()
    gemini = ProveedorGemini()
    reglas = ProveedorReglas()

    mapa = {
        "openai_compatible": [openai_comp, gemini, ollama, reglas],
        "ollama": [ollama, openai_comp, gemini, reglas],
        "lm_studio": [lm_studio, ollama, openai_comp, gemini, reglas],
        "gemini": [gemini, openai_comp, ollama, reglas],
        "auto": [ollama, lm_studio, openai_comp, gemini, reglas],
        "reglas": [reglas],
    }
    return ProveedorEnCadena(mapa.get(preferido, [openai_comp, reglas]))


def obtener_transcriptor_voz() -> TranscriptorVoz:
    preferido = getattr(settings, "IA_PROVEEDOR", "auto").strip().lower()
    whisper = TranscriptorWhisperLocal()
    multimodal = TranscriptorMultimodalIA()
    if preferido == "openai_compatible":
        return TranscriptorEnCadena([multimodal, whisper])
    return TranscriptorEnCadena([whisper, multimodal])


def obtener_extractor_vision() -> ExtractorVisionUML:
    return ExtractorVisionEnCadena(
        primario=ExtractorVisionMultimodal(),
        respaldo=ExtractorVisionHeuristico(),
    )


def estado_salud_ia() -> dict:
    preferido = getattr(settings, "IA_PROVEEDOR", "auto").strip().lower()
    openai_comp = ProveedorOpenAICompatible()
    ollama = ProveedorOllama()
    lm_studio = ProveedorLMStudio()
    gemini = ProveedorGemini()
    whisper = TranscriptorWhisperLocal()
    audio_ia = TranscriptorMultimodalIA()
    vision = ExtractorVisionMultimodal()

    openai_ok = openai_comp.disponible()
    ollama_ok = ollama.disponible() if preferido in {"ollama", "auto"} else False
    lm_ok = lm_studio.disponible() if preferido in {"lm_studio", "auto"} else False
    gemini_ok = gemini.disponible()

    if preferido == "openai_compatible" and openai_ok:
        activo = f"{openai_comp.modelo} (OpenAI-compatible)"
    elif preferido == "ollama" and ollama_ok:
        activo = f"ollama ({ollama.modelo_principal})"
    elif preferido == "lm_studio" and lm_ok:
        activo = f"lm_studio ({lm_studio.modelo})"
    elif preferido == "gemini" and gemini_ok:
        activo = "gemini (rotación 429)"
    elif preferido == "auto":
        if ollama_ok:
            activo = f"ollama ({ollama.modelo_principal})"
        elif lm_ok:
            activo = f"lm_studio ({lm_studio.modelo})"
        elif openai_ok:
            activo = f"{openai_comp.modelo} (OpenAI-compatible)"
        elif gemini_ok:
            activo = "gemini (rotación 429)"
        else:
            activo = "reglas+rag (local)"
    else:
        activo = "reglas+rag (local)"

    return {
        "configurado": preferido,
        "proveedor_activo": activo,
        "proveedores": {
            "reglas": True,
            "openai_compatible": openai_ok,
            "ollama": ollama_ok,
            "lm_studio": lm_ok,
            "gemini": gemini_ok,
        },
        "whisper_disponible": audio_ia.disponible() or (whisper.disponible() if preferido in {"ollama", "auto"} else False),
        "vision_disponible": vision.disponible(),
    }
