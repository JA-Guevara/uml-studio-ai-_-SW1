"""Puertos (Protocolos) del dominio de asistente_ia.

Los servicios solo dependen de estos protocolos; las implementaciones concretas
(Ollama, LM Studio, Gemini, Whisper, Visión, Reglas) se ensamblan en `contenedor.py`.
"""
from __future__ import annotations

from typing import Callable, Protocol

from diagramador.asistente_ia.domain.contratos import ContextoConversacionIA, ResultadoIA

ProgresoIA = Callable[[dict], None]


class ProveedorIA(Protocol):
    nombre: str

    def disponible(self) -> bool: ...

    def generar_respuesta(self, contexto: ContextoConversacionIA) -> ResultadoIA: ...


class ProveedorIAIncremental(ProveedorIA, Protocol):
    def generar_respuesta_stream(self, contexto: ContextoConversacionIA, emitir: ProgresoIA) -> ResultadoIA: ...


class TranscriptorVoz(Protocol):
    nombre: str

    def disponible(self) -> bool: ...

    def transcribir(self, audio_bytes: bytes, nombre_archivo: str, mime: str) -> str: ...


class ExtractorVisionUML(Protocol):
    nombre: str

    def disponible(self) -> bool: ...

    def extraer_desde_imagen(
        self,
        imagen_bytes: bytes,
        mime: str,
        modelo_actual: dict,
    ) -> ResultadoIA: ...


class ProveedorEmbeddings(Protocol):
    nombre: str

    def generar(self, textos: list[str]) -> list[list[float]] | None: ...
