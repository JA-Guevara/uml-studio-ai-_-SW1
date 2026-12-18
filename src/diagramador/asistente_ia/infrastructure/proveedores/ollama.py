"""Proveedor de IA local mediante Ollama (/api/tags y /api/chat con salida JSON)."""
from __future__ import annotations

import logging

import httpx
from django.conf import settings

from diagramador.asistente_ia.domain.contratos import ContextoConversacionIA, ResultadoIA
from diagramador.asistente_ia.domain.errores import ConsultaIACancelada, ProveedorIANoDisponible
from diagramador.asistente_ia.domain.puertos import ProgresoIA
from diagramador.asistente_ia.infrastructure.proveedores._base import (
    construir_mensajes_ollama,
    es_respuesta_evasiva_recuperable,
    parsear_json_resultado_ia,
    validar_url_local_segura,
)
from diagramador.asistente_ia.infrastructure.proveedores.streaming import acumular_respuesta, fragmentos_ollama

logger = logging.getLogger(__name__)

_NOTA_CORRECCION_EVASIVA = (
    "\n\nCORRECCIÓN OBLIGATORIA: Ya tienes TODAS las clases, atributos y relaciones del diagrama arriba. "
    "NO digas que faltan detalles, NO dejes la respuesta cortada en ':' ni devuelvas `acciones: []` cuando pidieron cambios. "
    "Si pidieron dar o completar atributos de una clase (o clases en blanco), devuelve acciones `agregar_atributo` concretas; "
    "si pidieron conectar una clase aislada, devuelve la acción `crear_relacion` concreta; siempre con `modo: \"ops\"`."
)


class ProveedorOllama:
    nombre = "ollama"

    def __init__(self) -> None:
        self.base_url = getattr(settings, "OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
        self.modelo_principal = getattr(settings, "OLLAMA_MODELO", "qwen2.5-coder:3b")
        self.modelos_respaldo = list(getattr(settings, "OLLAMA_MODELOS_RESPALDO", []))
        self.timeout = float(getattr(settings, "IA_TIMEOUT_SEGUNDOS", 90))
        self.num_ctx = max(2048, int(getattr(settings, "OLLAMA_NUM_CTX", 4096)))
        self.num_predict = max(512, int(getattr(settings, "OLLAMA_NUM_PREDICT", 1200)))
        self.keep_alive = getattr(settings, "OLLAMA_KEEP_ALIVE", "10m")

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

    def _candidatos_disponibles(self) -> list[str]:
        base = [self.modelo_principal] + [
            m for m in self.modelos_respaldo if m and m != self.modelo_principal
        ]
        instalados = self.listar_modelos()
        if not instalados:
            return base
        filtrados = [
            m for m in base
            if any(i == m or (":" not in m and i == f"{m}:latest") for i in instalados)
        ]
        return filtrados or base

    def _opciones_chat(self, *, temperatura: float = 0.12) -> dict:
        return {
            "temperature": temperatura,
            "num_ctx": self.num_ctx,
            "num_predict": self.num_predict,
            "repeat_penalty": 1.12,
        }

    def _mensajes_reintento(self, mensajes: list[dict]) -> list[dict]:
        copia = [dict(m) for m in mensajes]
        if copia and copia[-1].get("role") == "user":
            copia[-1]["content"] = str(copia[-1].get("content") or "") + _NOTA_CORRECCION_EVASIVA
        return copia

    def generar_respuesta(self, contexto: ContextoConversacionIA) -> ResultadoIA:
        if not validar_url_local_segura(self.base_url):
            raise ProveedorIANoDisponible("URL de Ollama inválida.")

        candidatos = self._candidatos_disponibles()
        mensajes = construir_mensajes_ollama(contexto)
        ultimo_error: Exception | None = None

        with httpx.Client(timeout=self.timeout) as cliente:
            for modelo in candidatos:
                try:
                    res = cliente.post(
                        f"{self.base_url}/api/chat",
                        json={
                            "model": modelo,
                            "stream": False,
                            "format": "json",
                            "keep_alive": self.keep_alive,
                            "options": self._opciones_chat(),
                            "messages": mensajes,
                        },
                    )
                    if res.status_code >= 400:
                        ultimo_error = RuntimeError(f"Ollama HTTP {res.status_code}")
                        continue
                    contenido = (res.json().get("message") or {}).get("content") or ""
                    resultado = parsear_json_resultado_ia(contenido, motor=f"ollama:{modelo}")
                    if es_respuesta_evasiva_recuperable(resultado, contexto):
                        logger.info("Ollama (%s) devolvió respuesta evasiva; reintentando con refuerzo.", modelo)
                        res2 = cliente.post(
                            f"{self.base_url}/api/chat",
                            json={
                                "model": modelo,
                                "stream": False,
                                "format": "json",
                                "keep_alive": self.keep_alive,
                                "options": self._opciones_chat(temperatura=0.18),
                                "messages": self._mensajes_reintento(mensajes),
                            },
                        )
                        if res2.status_code < 400:
                            contenido2 = (res2.json().get("message") or {}).get("content") or ""
                            try:
                                resultado = parsear_json_resultado_ia(contenido2, motor=f"ollama:{modelo}")
                            except Exception:
                                pass
                    return resultado
                except Exception as exc:
                    logger.debug("Ollama falló con modelo %s: %s", modelo, exc)
                    ultimo_error = exc

        raise ProveedorIANoDisponible(f"Ollama no pudo responder: {ultimo_error}")

    def generar_respuesta_stream(self, contexto: ContextoConversacionIA, emitir: ProgresoIA) -> ResultadoIA:
        if not validar_url_local_segura(self.base_url):
            raise ProveedorIANoDisponible("URL de Ollama inválida.")
        candidatos = self._candidatos_disponibles()
        mensajes = construir_mensajes_ollama(contexto)
        with httpx.Client(timeout=self.timeout) as cliente:
            for modelo in candidatos:
                motor = f"ollama:{modelo}"
                emitir({"evento": "reinicio", "motor": motor, "texto": ""})
                try:
                    with cliente.stream(
                        "POST",
                        f"{self.base_url}/api/chat",
                        json={
                            "model": modelo,
                            "stream": True,
                            "format": "json",
                            "keep_alive": self.keep_alive,
                            "options": self._opciones_chat(),
                            "messages": mensajes,
                        },
                    ) as res:
                        res.raise_for_status()
                        resultado = acumular_respuesta(fragmentos_ollama(res.iter_lines()), motor, emitir)
                    if es_respuesta_evasiva_recuperable(resultado, contexto):
                        logger.info("Ollama stream (%s) devolvió respuesta evasiva; reintentando con refuerzo.", modelo)
                        emitir({"evento": "reinicio", "motor": motor, "texto": ""})
                        try:
                            with cliente.stream(
                                "POST",
                                f"{self.base_url}/api/chat",
                                json={
                                    "model": modelo,
                                    "stream": True,
                                    "format": "json",
                                    "keep_alive": self.keep_alive,
                                    "options": self._opciones_chat(temperatura=0.18),
                                    "messages": self._mensajes_reintento(mensajes),
                                },
                            ) as res2:
                                res2.raise_for_status()
                                return acumular_respuesta(fragmentos_ollama(res2.iter_lines()), motor, emitir)
                        except ConsultaIACancelada:
                            raise
                        except (ValueError, httpx.HTTPError, TypeError, AttributeError):
                            return resultado
                    return resultado
                except ConsultaIACancelada:
                    raise
                except (ValueError, httpx.HTTPError, TypeError, AttributeError) as exc:
                    logger.warning("Ollama stream falló con modelo %s: %s", modelo, exc)
                    continue
        raise ProveedorIANoDisponible("Ollama no pudo completar la transmisión.")
