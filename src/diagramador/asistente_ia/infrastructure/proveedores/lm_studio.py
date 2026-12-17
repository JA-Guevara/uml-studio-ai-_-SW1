"""Proveedor de IA local compatible con LM Studio / OpenAI (/chat/completions)."""
from __future__ import annotations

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
from diagramador.asistente_ia.infrastructure.proveedores.streaming import acumular_respuesta, fragmentos_compatible


class ProveedorLMStudio:
    nombre = "lm_studio"

    def __init__(self) -> None:
        self.base_url = getattr(settings, "LM_STUDIO_BASE_URL", "http://127.0.0.1:1234/v1").rstrip("/")
        self.modelo = getattr(settings, "LM_STUDIO_MODELO", "qwen2.5-coder-7b-instruct")
        self.timeout = float(getattr(settings, "IA_TIMEOUT_SEGUNDOS", 90))

    def disponible(self) -> bool:
        if not validar_url_local_segura(self.base_url):
            return False
        try:
            with httpx.Client(timeout=2.0) as cliente:
                res = cliente.get(f"{self.base_url}/models")
                return res.status_code == 200
        except Exception:
            return False

    def generar_respuesta(self, contexto: ContextoConversacionIA) -> ResultadoIA:
        if not validar_url_local_segura(self.base_url):
            raise ProveedorIANoDisponible("URL de LM Studio inválida.")
        try:
            with httpx.Client(timeout=self.timeout) as cliente:
                res = cliente.post(
                    f"{self.base_url}/chat/completions",
                    json={
                        "model": self.modelo,
                        "temperature": 0.15,
                        "messages": [
                            {"role": "system", "content": cargar_prompt_sistema()},
                            {"role": "user", "content": construir_prompt_usuario(contexto)},
                        ],
                    },
                )
                res.raise_for_status()
                contenido = res.json()["choices"][0]["message"]["content"]
                return parsear_json_resultado_ia(contenido, motor=f"lm_studio:{self.modelo}")
        except Exception as exc:
            raise ProveedorIANoDisponible(f"LM Studio no pudo responder: {exc}") from exc

    def generar_respuesta_stream(self, contexto: ContextoConversacionIA, emitir: ProgresoIA) -> ResultadoIA:
        if not validar_url_local_segura(self.base_url):
            raise ProveedorIANoDisponible("URL de LM Studio inválida.")
        motor = f"lm_studio:{self.modelo}"
        emitir({"evento": "reinicio", "motor": motor, "texto": ""})
        try:
            with httpx.Client(timeout=self.timeout) as cliente, cliente.stream(
                "POST", f"{self.base_url}/chat/completions", json={
                    "model": self.modelo, "temperature": 0.15, "stream": True,
                    "messages": [{"role": "system", "content": cargar_prompt_sistema()},
                                 {"role": "user", "content": construir_prompt_usuario(contexto)}],
                },
            ) as res:
                res.raise_for_status()
                return acumular_respuesta(fragmentos_compatible(res.iter_lines()), motor, emitir)
        except ConsultaIACancelada:
            raise
        except (ValueError, httpx.HTTPError, TypeError, AttributeError) as exc:
            raise ProveedorIANoDisponible("LM Studio no pudo completar la transmisión.") from exc
