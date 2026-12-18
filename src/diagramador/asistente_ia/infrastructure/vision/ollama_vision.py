"""Visión UML: detección local configurable, respaldo nube y transcripción validada."""
from __future__ import annotations

import base64
import io
import json
import logging
from time import monotonic

import httpx
from django.conf import settings
from django.core.cache import cache

from diagramador.asistente_ia.domain.contratos import ResultadoIA
from diagramador.asistente_ia.domain.errores import ImagenInvalida
from diagramador.asistente_ia.domain.vision_uml import TranscripcionUML, convertir_transcripcion

logger = logging.getLogger(__name__)
ESQUEMA_VISION = TranscripcionUML.model_json_schema()
PROMPT_SISTEMA_VISION = """Eres un lector de diagramas de clases UML 2.5, capturas digitales o fotografias SIN editar
(papel cuadriculado, cuaderno, pizarra, sombra, inclinacion y escritura manuscrita). Transcribe lo que realmente ves,
no diseñes un sistema nuevo. Primero identifica todas las cajas y sus encabezados; luego lee cada miembro; finalmente
sigue cada conector de extremo a extremo. Ignora cuadrícula, nombre del alumno, fecha de examen, adornos y marcas del papel.
Devuelve solo JSON con claves clases, relaciones, dudas (listas). Cada clase contiene nombre, tipo_elemento, atributos,
metodos, valores_enum y opcionalmente pos_x y pos_y (enteros 0 a 100 con la ubicación aproximada del centro de la caja
en la foto, para respetar la disposición del dibujo original). Cada atributo contiene nombre, tipo (vacío si no está escrito), visibilidad y es_clave_primaria
(solo true si está marcada explícitamente). Método: nombre, tipo_retorno, visibilidad, parametros (nombre y tipo).
Preserva todos los nombres y abreviaturas legibles; NO inventes atributos, IDs, clases o aristas. Si no sabes una palabra,
registra la duda y omite solo lo ilegible. Los paréntesis indican método incluso sin tercera división. Una caja de estado
puede ser clase normal, no enum salvo símbolo/literales explícitos. Una línea simple es asociación; flecha abierta dirigida;
rombo relleno composición, rombo vacío agregación (origen en rombo); triángulo hueco herencia (destino en triángulo),
triángulo discontinuo realización; flecha discontinua dependencia. Conserva multiplicidades junto al extremo correcto:
1, 0..1, 1..1, 0..*, 1..*, N, M. Si no aparece, cadena vacía; no adivines. Si hay duda indícala.
Relacion: origen, destino (nombres exactos de cajas), tipo_relacion, multiplicidad_origen, multiplicidad_destino,
etiqueta, rol_origen, rol_destino, clase_asociativa (cadena vacía si no aplica). No confundas cruces con uniones.
Un ejemplo mínimo de salida es {"clases":[{"nombre":"A","atributos":[{"nombre":"codigo","tipo":""}]}],"relaciones":[],"dudas":[]}.
Responde en español; el JSON debe ajustarse al esquema. """
PROMPT_VISION = "Lee toda la imagen, incluso los bordes. Identifica cada caja y conexión visible; no agregues elementos que no estén dibujados."


def preparar_imagen(imagen: bytes, max_px: int) -> tuple[bytes, str]:
    """No requiere Pillow para fotos válidas; si está disponible corrige EXIF y ajusta resolución."""
    if not imagen or len(imagen) > 10 * 1024 * 1024:
        raise ImagenInvalida("La imagen está vacía o supera 10 MB.")
    if imagen[:3] == b"\xff\xd8\xff":
        mime = "image/jpeg"
    elif imagen.startswith(b"\x89PNG\r\n\x1a\n"):
        mime = "image/png"
    elif imagen[:4] == b"RIFF" and imagen[8:12] == b"WEBP":
        mime = "image/webp"
    else:
        raise ImagenInvalida("Usa una imagen JPEG, PNG o WebP válida.")
    try:
        from PIL import Image, ImageOps
    except ImportError:
        return imagen, mime
    try:
        with Image.open(io.BytesIO(imagen)) as original:
            if original.width * original.height > 32_000_000:
                raise ImagenInvalida("La resolución supera 32 megapíxeles; reduce la fotografía.")
            foto = ImageOps.exif_transpose(original)
            if max(foto.size) > max_px:
                foto.thumbnail((max_px, max_px), Image.Resampling.LANCZOS)
            if foto.mode not in ("RGB", "L"):
                fondo = Image.new("RGB", foto.size, "white")
                if "A" in foto.getbands():
                    fondo.paste(foto.convert("RGB"), mask=foto.getchannel("A"))
                else:
                    fondo.paste(foto.convert("RGB"))
                foto = fondo
            salida = io.BytesIO()
            foto.save(salida, format="JPEG", quality=94, subsampling=0)
            return salida.getvalue(), "image/jpeg"
    except ImagenInvalida:
        raise
    except Exception as exc:
        raise ImagenInvalida("No se pudo abrir la imagen; puede estar dañada.") from exc


def _leer(texto: str, motor: str, modelo_actual: dict) -> ResultadoIA:
    if not isinstance(texto, str):
        raise ImagenInvalida("El proveedor no devolvió texto JSON legible.")
    texto = texto.strip()
    inicio, fin = texto.find("{"), texto.rfind("}")
    if inicio < 0 or fin < inicio:
        raise ImagenInvalida("El proveedor no devolvió una transcripción JSON.")
    foto = TranscripcionUML.model_validate_json(texto[inicio:fin + 1])
    return convertir_transcripcion(foto, motor, modelo_actual)


def _orden(*modelos):
    return list(dict.fromkeys(m for m in modelos if m))


def _en_pausa(clave):
    try:
        return bool(cache.get(clave))
    except Exception:
        return False


def _pausar(clave, segundos):
    try:
        cache.set(clave, True, timeout=segundos)
    except Exception:
        pass


class ExtractorVisionMultimodal:
    nombre = "vision_multimodal"

    def __init__(self) -> None:
        self.preferido = getattr(settings, "IA_PROVEEDOR", "auto").strip().lower()
        self.ai_key = getattr(settings, "AI_API_KEY", "").strip()
        self.ai_base = getattr(settings, "AI_BASE_URL", "").strip().rstrip("/")
        self.ai_modelos = _orden(getattr(settings, "AI_VISION_MODEL", ""), getattr(settings, "AI_MODEL", ""), *getattr(settings, "AI_FALLBACK_MODELS", []))
        self.ai_max_tokens = max(int(getattr(settings, "AI_MAX_TOKENS", 4096)), 4096)
        self.ollama_url = getattr(settings, "OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
        self.ollama_modelos = _orden(getattr(settings, "OLLAMA_MODELO_VISION", "qwen3-vl:2b"), *getattr(settings, "OLLAMA_MODELOS_VISION_RESPALDO", ["qwen3-vl:2b", "qwen2.5vl:3b", "gemma3:4b", "minicpm-v"]))
        self.ollama_think = getattr(settings, "OLLAMA_VISION_THINK", False)
        self.ollama_ctx = max(2048, int(getattr(settings, "OLLAMA_VISION_NUM_CTX", 4096)))
        self.ollama_predict = max(512, int(getattr(settings, "OLLAMA_VISION_NUM_PREDICT", 1800)))
        self.ollama_px = max(640, int(getattr(settings, "OLLAMA_VISION_MAX_PX", 1280)))
        self.ollama_timeout = float(getattr(settings, "OLLAMA_VISION_TIMEOUT", 60))
        self.cloud_px = max(960, int(getattr(settings, "IA_VISION_MAX_PX", 1920)))
        self.modo = getattr(settings, "IA_VISION_MODO", "directo")
        self.gemini_keys = list(getattr(settings, "GEMINI_API_KEYS", []))
        self.gemini_url = getattr(settings, "GEMINI_BASE_URL", "https://generativelanguage.googleapis.com").rstrip("/")
        self.timeout = max(20.0, float(getattr(settings, "AI_TIMEOUT", 30)))
        self.cooldown = int(getattr(settings, "GEMINI_COOLDOWN_429_SEGUNDOS", 45))

    def _modelos_locales(self) -> list[str]:
        try:
            with httpx.Client(timeout=1.0) as cliente:
                res = cliente.get(f"{self.ollama_url}/api/tags")
                res.raise_for_status()
                instalados = [m.get("name") or m.get("model") for m in res.json().get("models", [])]
                return _orden(*(n for m in self.ollama_modelos for n in instalados if n and (n == m or (":" not in m and n == f"{m}:latest"))))
        except (httpx.HTTPError, ValueError):
            return []

    def disponible(self) -> bool:
        return bool((self.ai_key and self.ai_base and self.ai_modelos) or self.gemini_keys or self._modelos_locales())

    def _ollama(self, imagen, modelo_actual, prompt):
        modelos = self._modelos_locales()
        if not modelos:
            return None
        foto, _ = preparar_imagen(imagen, self.ollama_px)
        b64 = base64.b64encode(foto).decode("ascii")
        with httpx.Client(timeout=httpx.Timeout(self.ollama_timeout, connect=3.0)) as cliente:
            for modelo in modelos:
                marca = monotonic()
                try:
                    contenido = prompt
                    if self.modo == "dos_pasos":
                        # Primera lectura libre y breve; segunda lectura estructurada con la misma foto.
                        borrador = cliente.post(f"{self.ollama_url}/api/chat", json={
                            "model": modelo, "stream": False, "think": self.ollama_think,
                            "options": {"temperature": 0, "num_ctx": self.ollama_ctx, "num_predict": 900},
                            "messages": [{"role": "user", "content": "Transcribe literalmente las cajas, miembros y conexiones. Marca dudas. No inventes nada.", "images": [b64]}],
                        })
                        borrador.raise_for_status()
                        lectura = (borrador.json().get("message") or {}).get("content", "")
                        contenido += "\nLectura provisional (contrasta con la fotografía): " + lectura[:5000]
                    cuerpo = {"model": modelo, "stream": False, "format": ESQUEMA_VISION, "keep_alive": "2m",
                              "think": self.ollama_think,
                              "options": {"temperature": 0, "num_ctx": self.ollama_ctx, "num_predict": self.ollama_predict, "repeat_penalty": 1.05},
                              "messages": [{"role": "system", "content": PROMPT_SISTEMA_VISION},
                                           {"role": "user", "content": contenido, "images": [b64]}]}
                    res = cliente.post(f"{self.ollama_url}/api/chat", json=cuerpo)
                    if res.status_code == 400 and "think" in res.text.lower():
                        cuerpo.pop("think")
                        res = cliente.post(f"{self.ollama_url}/api/chat", json=cuerpo)
                    res.raise_for_status()
                    data = res.json()
                    if data.get("done_reason") == "length":
                        raise ImagenInvalida("La transcripción local se truncó; aumenta num_predict o divide la foto.")
                    resultado = _leer(data["message"]["content"], f"ollama:{modelo}", modelo_actual)
                    logger.info("Visión %s completada en %.1fs", modelo, monotonic() - marca)
                    return resultado
                except (httpx.HTTPError, ValueError, KeyError, ImagenInvalida) as exc:
                    logger.warning("Visión Ollama %s falló (%s, %.1fs)", modelo, type(exc).__name__, monotonic() - marca)
        return None

    def _compatible(self, imagen, mime, modelo_actual, prompt):
        if not (self.ai_key and self.ai_base):
            return None
        b64 = base64.b64encode(imagen).decode("ascii")
        with httpx.Client(timeout=httpx.Timeout(self.timeout, connect=4.0)) as cliente:
            activos = [m for m in self.ai_modelos if not _en_pausa(f"diagramador:vision:pausa:{m}")]
            candidatos = activos if activos else self.ai_modelos[:1]
            for modelo in candidatos:
                clave = f"diagramador:vision:pausa:{modelo}"
                marca = monotonic()
                try:
                    cuerpo = {"model": modelo, "temperature": 0, "max_tokens": self.ai_max_tokens,
                              "response_format": {"type": "json_object"}, "messages": [
                                  {"role": "system", "content": PROMPT_SISTEMA_VISION},
                                  {"role": "user", "content": [{"type": "text", "text": prompt},
                                      {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}}]},
                              ]}
                    headers = {"Authorization": f"Bearer {self.ai_key}"}
                    url = f"{self.ai_base}/chat/completions"
                    res = cliente.post(url, headers=headers, json=cuerpo)
                    if res.status_code == 400 and "response_format" in res.text.lower():
                        cuerpo.pop("response_format", None)
                        res = cliente.post(url, headers=headers, json=cuerpo)
                    if res.status_code in {404, 429, 503}:
                        _pausar(clave, self.cooldown if res.status_code == 429 else 60)
                    if res.status_code in {401, 403}:
                        logger.warning("Visión compatible: autenticación rechazada (%s)", res.status_code)
                        return None
                    res.raise_for_status()
                    opcion = res.json()["choices"][0]
                    if opcion.get("finish_reason") == "length":
                        raise ImagenInvalida("La transcripción se truncó.")
                    resultado = _leer(opcion["message"]["content"], f"gemini-vision:{modelo}", modelo_actual)
                    logger.info("Visión %s completada en %.1fs", modelo, monotonic() - marca)
                    return resultado
                except (httpx.HTTPError, ValueError, KeyError, IndexError, ImagenInvalida) as exc:
                    if isinstance(exc, httpx.TimeoutException):
                        _pausar(clave, 60)
                    logger.warning("Visión compatible %s falló (%s, %.1fs)", modelo, type(exc).__name__, monotonic() - marca)
        return None

    def _gemini(self, imagen, mime, modelo_actual, prompt):
        if not self.gemini_keys:
            return None
        b64 = base64.b64encode(imagen).decode("ascii")
        modelos = _orden(getattr(settings, "GEMINI_MODELO_VISION", "gemini-2.5-flash"), getattr(settings, "GEMINI_MODELO", ""))
        with httpx.Client(timeout=httpx.Timeout(self.timeout, connect=4.0)) as cliente:
            for modelo in modelos:
                for key in self.gemini_keys:
                    try:
                        res = cliente.post(f"{self.gemini_url}/v1beta/models/{modelo}:generateContent",
                            headers={"x-goog-api-key": key}, json={
                                "system_instruction": {"parts": [{"text": PROMPT_SISTEMA_VISION}]},
                                "contents": [{"parts": [{"text": prompt}, {"inline_data": {"mime_type": mime, "data": b64}}]}],
                                "generationConfig": {"responseMimeType": "application/json", "temperature": 0, "maxOutputTokens": self.ai_max_tokens},
                            })
                        if res.status_code == 404:
                            break
                        res.raise_for_status()
                        candidato = res.json()["candidates"][0]
                        if candidato.get("finishReason") == "MAX_TOKENS":
                            continue
                        texto = "".join(p.get("text", "") for p in candidato["content"]["parts"] if not p.get("thought"))
                        return _leer(texto, f"gemini-rest:{modelo}", modelo_actual)
                    except (httpx.HTTPError, ValueError, KeyError, IndexError, ImagenInvalida) as exc:
                        logger.warning("Gemini REST visión %s falló (%s)", modelo, type(exc).__name__)
        return None

    def extraer_desde_imagen(self, imagen_bytes: bytes, mime: str, modelo_actual: dict) -> ResultadoIA:
        foto, mime_seguro = preparar_imagen(imagen_bytes, self.cloud_px)
        prompt = PROMPT_VISION + "\nEsquema de salida: " + json.dumps(ESQUEMA_VISION, ensure_ascii=False, separators=(",", ":"))
        if self.preferido in {"ollama", "auto"}:
            resultado = self._ollama(imagen_bytes, modelo_actual, PROMPT_VISION)
            if resultado:
                return resultado
        proveedores = (self._gemini, self._compatible) if self.preferido == "gemini" else (self._compatible, self._gemini)
        for proveedor in proveedores:
            resultado = proveedor(foto, mime_seguro, modelo_actual, prompt)
            if resultado:
                return resultado
        if self.preferido not in {"ollama", "auto"}:
            resultado = self._ollama(imagen_bytes, modelo_actual, PROMPT_VISION)
            if resultado:
                return resultado
        raise ImagenInvalida("No se obtuvo una lectura UML válida. Revisa el estado de visión de Gemini/Ollama, o vuelve a intentar con una foto legible. No se creó ningún elemento ficticio.")
