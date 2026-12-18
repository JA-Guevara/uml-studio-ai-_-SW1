"""Lectores de flujo NDJSON/SSE. Solo la respuesta textual es provisional.

Los fragmentos de las acciones UML nunca se emiten ni ejecutan; la respuesta
completa debe terminar y superar el mismo contrato Pydantic que el modo HTTP.
"""
from __future__ import annotations

import json
import time
from collections.abc import Iterable, Iterator

from diagramador.asistente_ia.domain.contratos import ResultadoIA, expandir_acciones_crudas
from diagramador.asistente_ia.domain.puertos import ProgresoIA

MAX_CARACTERES = 128_000


def _cadena_provisional(texto: str, inicio: int) -> str:
    """Decodifica únicamente el prefijo de una cadena JSON con escapes completos."""
    i = inicio + 1
    while i < len(texto):
        c = texto[i]
        if c == '"':
            break
        if c == "\\":
            if i + 1 >= len(texto):
                break
            longitud = 6 if texto[i + 1] == "u" else 2
            if i + longitud > len(texto):
                break
            i += longitud
        elif ord(c) < 32:
            break
        else:
            i += 1
    try:
        resultado = json.loads(texto[inicio:i] + '"')
        # Una secuencia Unicode de dos mitades puede llegar en fragmentos separados.
        return resultado.encode("utf-16", errors="surrogatepass").decode("utf-16", errors="replace")
    except (ValueError, UnicodeError):
        return ""


def previsualizar_respuesta(texto: str) -> str:
    """Localiza la propiedad respuesta en el objeto raíz, no dentro de acciones."""
    inicio = texto.find("{")
    if inicio == -1:
        return ""
    decodificador = json.JSONDecoder()
    i = inicio + 1
    while i < len(texto):
        while i < len(texto) and texto[i].isspace():
            i += 1
        try:
            clave, i = decodificador.raw_decode(texto, i)
        except ValueError:
            return ""
        if not isinstance(clave, str):
            return ""
        while i < len(texto) and texto[i].isspace():
            i += 1
        if i >= len(texto) or texto[i] != ":":
            return ""
        i += 1
        while i < len(texto) and texto[i].isspace():
            i += 1
        if clave == "respuesta":
            return _cadena_provisional(texto, i) if i < len(texto) and texto[i] == '"' else ""
        try:
            _, i = decodificador.raw_decode(texto, i)
        except ValueError:
            return ""
        while i < len(texto) and texto[i].isspace():
            i += 1
        if i >= len(texto) or texto[i] != ",":
            return ""
        i += 1
    return ""


def _eventos_sse(lineas: Iterable[str]) -> Iterator[str]:
    datos: list[str] = []
    for linea in lineas:
        if not linea.strip():
            if datos:
                yield "\n".join(datos)
                datos.clear()
        elif linea.startswith("data:"):
            datos.append(linea[5:].lstrip(" "))
    if datos:
        yield "\n".join(datos)


def fragmentos_ollama(lineas: Iterable[str]) -> Iterator[str]:
    terminado = False
    for linea in lineas:
        if not linea.strip():
            continue
        dato = json.loads(linea)
        if dato.get("error"):
            raise ValueError("Ollama devolvió un error durante la transmisión")
        contenido = (dato.get("message") or {}).get("content")
        yield contenido if isinstance(contenido, str) else ""
        if dato.get("done") is True:
            if dato.get("done_reason") not in (None, "stop"):
                raise ValueError("Respuesta Ollama incompleta")
            terminado = True
            break
    if not terminado:
        raise ValueError("La transmisión de Ollama se interrumpió")


def fragmentos_compatible(lineas: Iterable[str]) -> Iterator[str]:
    terminado = False
    for evento in _eventos_sse(lineas):
        if evento == "[DONE]":
            terminado = True
            break
        dato = json.loads(evento)
        if dato.get("error"):
            raise ValueError("El proveedor devolvió un error durante la transmisión")
        opciones = dato.get("choices") or []
        if not opciones:
            yield ""
            continue
        opcion = opciones[0]
        contenido = (opcion.get("delta") or {}).get("content")
        yield contenido if isinstance(contenido, str) else ""
        razon = opcion.get("finish_reason")
        if razon:
            if razon != "stop":
                raise ValueError("Respuesta del proveedor incompleta")
            terminado = True
    if not terminado:
        raise ValueError("La transmisión compatible se interrumpió")


def fragmentos_gemini(lineas: Iterable[str]) -> Iterator[str]:
    terminado = False
    for evento in _eventos_sse(lineas):
        dato = json.loads(evento)
        if dato.get("error"):
            raise ValueError("Gemini devolvió un error durante la transmisión")
        candidatos = dato.get("candidates") or []
        if not candidatos:
            yield ""
            continue
        candidato = candidatos[0]
        yield "".join(parte["text"] for parte in (candidato.get("content") or {}).get("parts") or []
                      if isinstance(parte.get("text"), str) and not parte.get("thought"))
        razon = candidato.get("finishReason")
        if razon:
            if razon != "STOP":
                raise ValueError("Respuesta Gemini incompleta")
            terminado = True
    if not terminado:
        raise ValueError("La transmisión Gemini se interrumpió")


def acumular_respuesta(fragmentos: Iterable[str], motor: str, emitir: ProgresoIA) -> ResultadoIA:
    """Acumula JSON con límite y actualiza el borrador a un máximo de ~8 Hz."""
    buffer = ""
    cantidad = 0
    anterior = 0.0
    inicio = time.monotonic()
    for fragmento in fragmentos:
        buffer += fragmento
        cantidad += bool(fragmento)
        if len(buffer) > MAX_CARACTERES:
            raise ValueError("La respuesta IA superó el límite de tamaño")
        ahora = time.monotonic()
        if ahora - inicio > 180:
            raise ValueError("La transmisión superó el tiempo máximo")
        if ahora - anterior >= 0.125:
            emitir({"evento": "fragmento", "motor": motor, "texto": previsualizar_respuesta(buffer), "fragmentos": cantidad})
            anterior = ahora
    crudo = buffer.strip()
    if crudo.startswith("```") and crudo.endswith("```"):
        crudo = crudo[3:-3].strip()
        if crudo[:4].lower() == "json":
            crudo = crudo[4:].strip()
    datos = json.loads(crudo)
    if not isinstance(datos, dict) or not isinstance(datos.get("acciones", []), list):
        raise ValueError("La respuesta completa no es un objeto JSON")
    acciones = expandir_acciones_crudas(datos.get("acciones", []))
    modo = datos.get("modo") if datos.get("modo") in {"ops", "question", "message"} else (
        "ops" if acciones else "message"
    )
    resultado = ResultadoIA.model_validate({
        **datos,
        "modo": modo,
        "respuesta": str(datos.get("respuesta") or "Listo."),
        "acciones": acciones,
        "motor": motor,
    })
    emitir({"evento": "fragmento", "motor": motor, "texto": resultado.respuesta, "fragmentos": cantidad})
    return resultado
