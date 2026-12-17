"""Proveedor de IA local mediante Ollama (/api/tags y /api/chat con salida JSON)."""
from __future__ import annotations

import logging

import httpx
from django.conf import settings

from diagramador.asistente_ia.domain.contratos import ContextoConversacionIA, ResultadoIA
from diagramador.asistente_ia.domain.errores import ConsultaIACancelada, ProveedorIANoDisponible
from diagramador.asistente_ia.domain.puertos import ProgresoIA
from diagramador.asistente_ia.infrastructure.proveedores._base import (
    cargar_prompt_sistema,
    construir_prompt_usuario,
    parsear_json_resultado_ia,
    validar_url_local_segura,
)
from diagramador.asistente_ia.infrastructure.proveedores.streaming import acumular_respuesta, fragmentos_ollama

logger = logging.getLogger(__name__)


class ProveedorOllama:
    nombre = "ollama"

    def __init__(self) -> None:
        self.base_url = getattr(settings, "OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
        self.modelo_principal = getattr(settings, "OLLAMA_MODELO", "qwen2.5-coder:3b")
        self.modelos_respaldo = list(getattr(settings, "OLLAMA_MODELOS_RESPALDO", []))
        self.timeout = float(getattr(settings, "IA_TIMEOUT_SEGUNDOS", 90))

    def listar_modelos(self) -> list[str]:
        if not validar_url_local_segura(self.base_url):
            return []
        try:
            with httpx.Client(timeout=2.0) as cliente:
                res = cliente.get(f"{self.base_url}/api/tags")
                if res.status_code == 200:
                    return [m.get("name", "") for m in res.json().get("models", []) if m.get("name")]
        except Exception:
            return []
        return []

    def disponible(self) -> bool:
        return bool(self.listar_modelos())

    def generar_respuesta(self, contexto: ContextoConversacionIA) -> ResultadoIA:
        if not validar_url_local_segura(self.base_url):
            raise ProveedorIANoDisponible("URL de Ollama inválida.")

        candidatos = [self.modelo_principal] + [
            m for m in self.modelos_respaldo if m != self.modelo_principal
        ]
        sistema = cargar_prompt_sistema()
        usuario_prompt = construir_prompt_usuario(contexto)
        ultimo_error: Exception | None = None

        with httpx.Client(timeout=self.timeout) as cliente:
            for modelo in candidatos:
                try:
                    res = cliente.post(
                        f"{self.base_url}/api/chat",
                        json={
                            "model": modelo,
                            "stream": False,
                            "format": ResultadoIA.model_json_schema(),
                            "options": {"temperature": 0.15},
                            "messages": [
                                {"role": "system", "content": sistema},
                                {"role": "user", "content": usuario_prompt},
                            ],
                        },
                    )
                    if res.status_code >= 400:
                        ultimo_error = RuntimeError(f"Ollama HTTP {res.status_code}")
                        continue
                    contenido = (res.json().get("message") or {}).get("content") or ""
                    return parsear_json_resultado_ia(contenido, motor=f"ollama:{modelo}")
                except Exception as exc:
                    logger.debug("Ollama falló con modelo %s: %s", modelo, exc)
                    ultimo_error = exc

        raise ProveedorIANoDisponible(f"Ollama no pudo responder: {ultimo_error}")

    def generar_respuesta_stream(self, contexto: ContextoConversacionIA, emitir: ProgresoIA) -> ResultadoIA:
        if not validar_url_local_segura(self.base_url):
            raise ProveedorIANoDisponible("URL de Ollama inválida.")
        candidatos = [self.modelo_principal] + [m for m in self.modelos_respaldo if m != self.modelo_principal]
        with httpx.Client(timeout=self.timeout) as cliente:
            for modelo in candidatos:
                motor = f"ollama:{modelo}"
                emitir({"evento": "reinicio", "motor": motor, "texto": ""})
                try:
                    with cliente.stream("POST", f"{self.base_url}/api/chat", json={
                        "model": modelo, "stream": True, "format": ResultadoIA.model_json_schema(),
                        "options": {"temperature": 0.15},
                        "messages": [{"role": "system", "content": cargar_prompt_sistema()},
                                     {"role": "user", "content": construir_prompt_usuario(contexto)}],
                    }) as res:
                        res.raise_for_status()
                        return acumular_respuesta(fragmentos_ollama(res.iter_lines()), motor, emitir)
                except ConsultaIACancelada:
                    raise
                except (ValueError, httpx.HTTPError, TypeError, AttributeError):
                    continue
        raise ProveedorIANoDisponible("Ollama no pudo completar la transmisión.")
