"""Adaptador de transcripción de voz local mediante servidor Whisper HTTP."""
from __future__ import annotations

import httpx
from django.conf import settings

from diagramador.asistente_ia.domain.errores import AudioInvalido


class TranscriptorWhisperLocal:
    nombre = "whisper_local"

    def __init__(self) -> None:
        self.base_url = getattr(settings, "WHISPER_URL", "http://127.0.0.1:8178").rstrip("/")
        self.idioma = getattr(settings, "WHISPER_IDIOMA", "es")
        self.modelo = getattr(settings, "WHISPER_MODELO", "small")

    def disponible(self) -> bool:
        try:
            with httpx.Client(timeout=1.5) as cliente:
                res = cliente.get(f"{self.base_url}/health")
                return res.status_code < 500
        except Exception:
            return False

    def transcribir(self, audio_bytes: bytes, nombre_archivo: str, mime: str) -> str:
        if not audio_bytes:
            raise AudioInvalido("El archivo de audio está vacío.")
        endpoints = [
            (f"{self.base_url}/inference", {"temperature": "0.0", "language": self.idioma, "response_format": "json"}),
            (f"{self.base_url}/v1/audio/transcriptions", {"model": self.modelo, "language": self.idioma}),
        ]
        ultimo_error = "Servidor Whisper local no responde"
        with httpx.Client(timeout=45.0) as cliente:
            for url, data in endpoints:
                try:
                    res = cliente.post(
                        url,
                        files={"file": (nombre_archivo or "voz.wav", audio_bytes, mime or "audio/wav")},
                        data=data,
                    )
                    if res.status_code == 200:
                        cuerpo = res.json()
                        texto = (cuerpo.get("text") or "").strip()
                        if texto:
                            return texto
                    ultimo_error = f"HTTP {res.status_code}"
                except Exception as exc:
                    ultimo_error = str(exc)

        raise AudioInvalido(
            f"No se pudo transcribir con Whisper local ({ultimo_error}). "
            "Verifica WHISPER_URL o dicta desde el micrófono del navegador."
        )
