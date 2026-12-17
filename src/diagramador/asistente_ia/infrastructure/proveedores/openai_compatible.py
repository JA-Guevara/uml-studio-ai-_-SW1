"""Proveedor OpenAI-compatible unificado (Gemini OpenAI) con rotación automática de modelos."""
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
    validar_url_local_segura,
)
from diagramador.asistente_ia.infrastructure.proveedores.streaming import acumular_respuesta, fragmentos_compatible

logger = logging.getLogger(__name__)


class ProveedorOpenAICompatible:
    nombre = "openai_compatible"

    def __init__(self) -> None:
        self.api_key: str = getattr(settings, "AI_API_KEY", "").strip()
        self.base_url: str = getattr(settings, "AI_BASE_URL", "").strip().rstrip("/")
        self.modelo: str = getattr(settings, "AI_MODEL", "gemini-3-flash-preview").strip()
        respaldos = list(getattr(settings, "AI_FALLBACK_MODELS", []))
        self.modelos: list[str] = [self.modelo] + [m for m in respaldos if m and m != self.modelo]
        self.timeout: float = float(getattr(settings, "AI_TIMEOUT", 30))
        self.max_tokens: int = int(getattr(settings, "AI_MAX_TOKENS", 4096))
        self.cooldown: int = int(getattr(settings, "GEMINI_COOLDOWN_429_SEGUNDOS", 45))
        self.cooldown_lento: int = 120

    def disponible(self) -> bool:
        return bool(self.api_key and self.base_url and validar_url_local_segura(self.base_url))

    def generar_respuesta(self, contexto: ContextoConversacionIA) -> ResultadoIA:
        if not self.disponible():
            raise ProveedorIANoDisponible("AI_API_KEY o AI_BASE_URL no configurados.")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        mensajes = [
            {"role": "system", "content": cargar_prompt_sistema()},
            {"role": "user", "content": construir_prompt_usuario(contexto)},
        ]
        ultimo_error = "Sin intentos válidos"

        with httpx.Client(timeout=self.timeout) as cliente:
            for modelo in self.modelos:
                clave_cd = f"diagramador:ai_openai:429:{modelo}"
                if cache.get(clave_cd):
                    continue
                cuerpo = {
                    "model": modelo,
                    "temperature": 0.15,
                    "max_tokens": self.max_tokens,
                    "response_format": {"type": "json_object"},
                    "messages": mensajes,
                }
                try:
                    res = cliente.post(f"{self.base_url}/chat/completions", headers=headers, json=cuerpo)
                    if res.status_code == 400 and "response_format" in res.text.lower():
                        cuerpo.pop("response_format", None)
                        res = cliente.post(f"{self.base_url}/chat/completions", headers=headers, json=cuerpo)

                    if res.status_code in {429, 503}:
                        cache.set(clave_cd, True, timeout=self.cooldown)
                        ultimo_error = f"HTTP {res.status_code} en {modelo}"
                        logger.warning("Rotando modelo Gemini tras %s", ultimo_error)
                        continue
                    if res.status_code == 404:
                        cache.set(clave_cd, True, timeout=self.cooldown_lento)
                        ultimo_error = f"HTTP 404 en {modelo}"
                        logger.warning("Modelo no disponible: %s", ultimo_error)
                        continue
                    if res.status_code >= 400:
                        ultimo_error = f"HTTP {res.status_code} en {modelo}"
                        logger.warning("Error HTTP en Gemini: %s", ultimo_error)
                        continue

                    contenido = res.json()["choices"][0]["message"]["content"]
                    return parsear_json_resultado_ia(contenido, motor=f"gemini:{modelo}")
                except httpx.TimeoutException:
                    cache.set(clave_cd, True, timeout=self.cooldown_lento)
                    ultimo_error = f"timeout ({self.timeout}s) en {modelo}"
                    logger.warning("Timeout en modelo %s; rotando al siguiente respaldo.", modelo)
                except Exception as exc:
                    ultimo_error = f"{modelo}: {exc}"
                    logger.warning("Fallo en modelo %s: %s", modelo, exc)

        raise ProveedorIANoDisponible(f"Ningún modelo Gemini pudo responder ({ultimo_error}).")

    def generar_respuesta_stream(self, contexto: ContextoConversacionIA, emitir: ProgresoIA) -> ResultadoIA:
        if not self.disponible():
            raise ProveedorIANoDisponible("Proveedor compatible no configurado.")
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        mensajes = [{"role": "system", "content": cargar_prompt_sistema()},
                    {"role": "user", "content": construir_prompt_usuario(contexto)}]
        with httpx.Client(timeout=self.timeout) as cliente:
            for modelo in self.modelos:
                clave_cd = f"diagramador:ai_openai:429:{modelo}"
                if cache.get(clave_cd):
                    continue
                motor = f"gemini:{modelo}"
                for con_formato in (True, False):
                    emitir({"evento": "reinicio", "motor": motor, "texto": ""})
                    cuerpo = {"model": modelo, "temperature": 0.15, "max_tokens": self.max_tokens,
                              "messages": mensajes, "stream": True}
                    if con_formato:
                        cuerpo["response_format"] = {"type": "json_object"}
                    try:
                        with cliente.stream("POST", f"{self.base_url}/chat/completions", headers=headers, json=cuerpo) as res:
                            if res.status_code in {429, 503}:
                                cache.set(clave_cd, True, timeout=self.cooldown)
                                logger.warning("Stream Gemini %s devolvió %s; rotando.", modelo, res.status_code)
                                break
                            if res.status_code == 404:
                                cache.set(clave_cd, True, timeout=self.cooldown_lento)
                                logger.warning("Stream Gemini %s no existe (404); rotando.", modelo)
                                break
                            if res.status_code == 400 and con_formato:
                                res.read()
                                if "response_format" in res.text.lower():
                                    continue
                            res.raise_for_status()
                            return acumular_respuesta(fragmentos_compatible(res.iter_lines()), motor, emitir)
                    except ConsultaIACancelada:
                        raise
                    except httpx.TimeoutException:
                        cache.set(clave_cd, True, timeout=self.cooldown_lento)
                        logger.warning("Stream timeout en %s; poniendo en pausa y rotando.", modelo)
                        break
                    except (ValueError, httpx.HTTPError, TypeError, AttributeError) as exc:
                        logger.warning("Fallo stream en %s: %s", modelo, exc)
                        break
        raise ProveedorIANoDisponible("El proveedor compatible no pudo completar la transmisión.")
