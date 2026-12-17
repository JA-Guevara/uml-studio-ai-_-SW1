"""Transcriptor de audio multimodal usando AI_BASE_URL + AI_TRANSCRIPTION_MODEL con respaldo."""
from __future__ import annotations

import base64

import httpx
from django.conf import settings

from diagramador.asistente_ia.domain.errores import AudioInvalido


class TranscriptorMultimodalIA:
    nombre = "ai_transcripcion"

    def __init__(self) -> None:
        self.api_key: str = getattr(settings, "AI_API_KEY", "").strip()
        self.base_url: str = getattr(settings, "AI_BASE_URL", "").strip().rstrip("/")
        principal = getattr(settings, "AI_TRANSCRIPTION_MODEL", "gemini-3.5-transcribe").strip()
        respaldos = list(getattr(settings, "AI_FALLBACK_MODELS", ["gemini-3.5-flash-lite"]))
        self.modelos: list[str] = [principal] + [m for m in respaldos if m and m != principal]
        self.timeout: float = float(getattr(settings, "AI_TIMEOUT", 25))
        self.max_tokens: int = int(getattr(settings, "AI_MAX_TOKENS", 1500))

    def disponible(self) -> bool:
        return bool(self.api_key and self.base_url and self.modelos)

    def _formato_audio(self, nombre_archivo: str, mime: str) -> str:
        low = f"{nombre_archivo} {mime}".lower()
        for fmt in ("wav", "mp3", "ogg", "flac", "webm", "m4a"):
            if fmt in low:
                return fmt
        return "wav"

    def transcribir(self, audio_bytes: bytes, nombre_archivo: str, mime: str) -> str:
        if not audio_bytes:
            raise AudioInvalido("El archivo de audio está vacío.")
        if not self.disponible():
            raise AudioInvalido("AI_API_KEY / AI_BASE_URL no configurados para transcripción.")

        b64 = base64.b64encode(audio_bytes).decode("ascii")
        formato = self._formato_audio(nombre_archivo, mime)
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        ultimo_error = "Sin respuesta"

        with httpx.Client(timeout=max(self.timeout, 25.0)) as cliente:
            for modelo in self.modelos:
                payload = {
                    "model": modelo,
                    "temperature": 0.0,
                    "max_tokens": min(self.max_tokens, 400),
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "text",
                                    "text": "Transcribe fielmente en español el audio de este comando UML. Devuelve solo el texto transcrito, sin comillas ni explicaciones.",
                                },
                                {
                                    "type": "input_audio",
                                    "input_audio": {"data": b64, "format": formato},
                                },
                            ],
                        }
                    ],
                }
                try:
                    res = cliente.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
                    if res.status_code >= 400:
                        ultimo_error = f"HTTP {res.status_code} en {modelo}"
                        continue
                    texto = (res.json()["choices"][0]["message"]["content"] or "").strip()
                    if texto:
                        return texto
                except Exception as exc:
                    ultimo_error = str(exc)

        raise AudioInvalido(f"No se pudo transcribir el audio ({ultimo_error}).")
