"""Respaldo explícito: sin visión no se simula haber leído una fotografía."""
from __future__ import annotations

from diagramador.asistente_ia.domain.contratos import ResultadoIA
from diagramador.asistente_ia.domain.errores import ImagenInvalida


class ExtractorVisionHeuristico:
    nombre = "vision_no_disponible"

    def disponible(self) -> bool:
        return False

    def extraer_desde_imagen(self, imagen_bytes: bytes, mime: str, modelo_actual: dict) -> ResultadoIA:
        raise ImagenInvalida("No hay un proveedor de visión disponible. Activa Ollama con qwen3-vl:2b o configura Gemini. No se crearon clases ficticias.")
