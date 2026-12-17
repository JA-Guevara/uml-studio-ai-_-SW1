"""Proveedor Gemini en la nube con rotación automática multi-clave y multi-modelo ante 429."""
from __future__ import annotations

import logging

import httpx
from django.conf import settings
from django.core.cache import cache

from diagramador.asistente_ia.domain.contratos import ContextoConversacionIA, ResultadoIA
from diagramador.asistente_ia.domain.errores import ConsultaIACancelada, ProveedorIANoDisponible
from diagramador.asistente_ia.domain.puertos import ProgresoIA
from diagramador.asistente_ia.infrastructure.proveedores._base import (
    cargar_prompt_sistema,
    construir_prompt_usuario,
    parsear_json_resultado_ia,
)
from diagramador.asistente_ia.infrastructure.proveedores.streaming import acumular_respuesta, fragmentos_gemini

logger = logging.getLogger(__name__)


class ProveedorGemini:
    nombre = "gemini"

    def __init__(self) -> None:
        self.api_keys: list[str] = list(getattr(settings, "GEMINI_API_KEYS", []))
        self.modelos: list[str] = list(
            getattr(settings, "GEMINI_MODELOS", ["gemini-2.5-flash", "gemini-2.0-flash"])
        )
        self.base_url = getattr(
            settings, "GEMINI_BASE_URL", "https://generativelanguage.googleapis.com"
        ).rstrip("/")
        self.cooldown = int(getattr(settings, "GEMINI_COOLDOWN_429_SEGUNDOS", 45))
        self.timeout = float(getattr(settings, "IA_TIMEOUT_SEGUNDOS", 60))

    def disponible(self) -> bool:
        return bool(self.api_keys)

    def _clave_cooldown(self, idx_key: int, modelo: str) -> str:
        return f"diagramador:gemini:429:{idx_key}:{modelo}"

    def generar_respuesta(self, contexto: ContextoConversacionIA) -> ResultadoIA:
        if not self.api_keys:
            raise ProveedorIANoDisponible("No hay claves GEMINI_API_KEYS configuradas.")

        sistema = cargar_prompt_sistema()
        usuario_prompt = construir_prompt_usuario(contexto)
        ultimo_error = "Sin intentos válidos"

        with httpx.Client(timeout=self.timeout) as cliente:
            for modelo in self.modelos:
                for idx_key, api_key in enumerate(self.api_keys):
                    clave_cd = self._clave_cooldown(idx_key, modelo)
                    if cache.get(clave_cd):
                        continue
                    url = f"{self.base_url}/v1beta/models/{modelo}:generateContent"
                    try:
                        res = cliente.post(
                            url,
                            headers={"x-goog-api-key": api_key},
                            json={
                                "system_instruction": {"parts": [{"text": sistema}]},
                                "contents": [{"role": "user", "parts": [{"text": usuario_prompt}]}],
                                "generationConfig": {
                                    "temperature": 0.15,
                                    "responseMimeType": "application/json",
                                },
                            },
                        )
                        if res.status_code == 429:
                            cache.set(clave_cd, True, timeout=self.cooldown)
                            ultimo_error = f"429 cuota agotada en {modelo} (clave #{idx_key + 1})"
                            logger.info("Rotando Gemini tras 429: %s", ultimo_error)
                            continue
                        if res.status_code >= 400:
                            ultimo_error = f"HTTP {res.status_code} en {modelo}"
                            continue
                        datos = res.json()
                        texto = (
                            datos.get("candidates", [{}])[0]
                            .get("content", {})
                            .get("parts", [{}])[0]
                            .get("text", "")
                        )
                        return parsear_json_resultado_ia(texto, motor=f"gemini:{modelo}")
                    except Exception:
                        ultimo_error = f"Error de transporte o formato en {modelo}"

        raise ProveedorIANoDisponible(f"Gemini no disponible tras rotación: {ultimo_error}")

    def generar_respuesta_stream(self, contexto: ContextoConversacionIA, emitir: ProgresoIA) -> ResultadoIA:
        if not self.api_keys:
            raise ProveedorIANoDisponible("No hay claves Gemini configuradas.")
        cuerpo = {"system_instruction": {"parts": [{"text": cargar_prompt_sistema()}]},
                  "contents": [{"role": "user", "parts": [{"text": construir_prompt_usuario(contexto)}]}],
                  "generationConfig": {"temperature": 0.15, "responseMimeType": "application/json"}}
        with httpx.Client(timeout=self.timeout) as cliente:
            for modelo in self.modelos:
                for idx_key, api_key in enumerate(self.api_keys):
                    clave_cd = self._clave_cooldown(idx_key, modelo)
                    if cache.get(clave_cd):
                        continue
                    motor = f"gemini:{modelo}"
                    emitir({"evento": "reinicio", "motor": motor, "texto": ""})
                    try:
                        with cliente.stream("POST", f"{self.base_url}/v1beta/models/{modelo}:streamGenerateContent",
                                            headers={"x-goog-api-key": api_key}, params={"alt": "sse"}, json=cuerpo) as res:
                            if res.status_code == 429:
                                cache.set(clave_cd, True, timeout=self.cooldown)
                                continue
                            res.raise_for_status()
                            return acumular_respuesta(fragmentos_gemini(res.iter_lines()), motor, emitir)
                    except ConsultaIACancelada:
                        raise
                    except (ValueError, httpx.HTTPError, TypeError, AttributeError):
                        continue
        raise ProveedorIANoDisponible("Gemini no pudo completar la transmisión.")
