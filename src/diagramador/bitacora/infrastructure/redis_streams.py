"""Adaptador Redis Streams (NoSQL clave-valor/streams) con respaldo transparente en SQL."""
from __future__ import annotations

import json
import logging

from django.conf import settings

logger = logging.getLogger(__name__)

_cliente_redis = None
_redis_verificado = False


def _obtener_redis():
    global _cliente_redis, _redis_verificado
    if not getattr(settings, "REDIS_ENABLED", False):
        return None
    if _redis_verificado:
        return _cliente_redis
    _redis_verificado = True
    try:
        import redis

        cli = redis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=1.5,
            socket_timeout=1.5,
        )
        cli.ping()
        _cliente_redis = cli
    except Exception:
        _cliente_redis = None
    return _cliente_redis


def _inyectar_redis_para_pruebas(cliente=None) -> None:
    global _cliente_redis, _redis_verificado
    _cliente_redis = cliente
    _redis_verificado = cliente is not None


def _clave_stream(diagrama_id: str) -> str:
    prefijo = getattr(settings, "REDIS_KEY_PREFIX", "diagramador")
    return f"{prefijo}:bitacora:{diagrama_id}"


def redis_streams_activo() -> bool:
    return _obtener_redis() is not None


def publicar_en_stream(
    *,
    evento_id: str,
    diagrama_id: str,
    usuario_id: str | None,
    origen: str,
    accion: str,
    resumen: str,
    fecha_iso: str,
    metadatos: dict | None = None,
) -> str | None:
    """Agrega un evento al Redis Stream del diagrama (XADD con MAXLEN aproximado)."""
    cli = _obtener_redis()
    if cli is None:
        return None
    try:
        maxlen = int(getattr(settings, "REDIS_CHANGE_LOG_MAXLEN", 10000))
        return cli.xadd(
            _clave_stream(str(diagrama_id)),
            {
                "evento_id": str(evento_id),
                "diagrama_id": str(diagrama_id),
                "usuario_id": str(usuario_id) if usuario_id else "",
                "origen": origen,
                "accion": accion,
                "resumen": resumen,
                "fecha_iso": fecha_iso,
                "metadatos": json.dumps(metadatos or {}, ensure_ascii=False),
            },
            maxlen=maxlen,
            approximate=True,
        )
    except Exception as exc:
        logger.debug("Redis Stream no disponible para bitácora (%s)", exc)
        return None


def leer_stream_reciente(diagrama_id: str, limite: int = 80) -> list[dict] | None:
    """Lee los últimos eventos desde Redis Streams (XREVRANGE). Devuelve None si no está activo."""
    cli = _obtener_redis()
    if cli is None:
        return None
    try:
        entradas = cli.xrevrange(_clave_stream(str(diagrama_id)), count=limite)
        if not entradas:
            return []
        resultado = []
        for entry_id, campos in entradas:
            try:
                meta = json.loads(campos.get("metadatos") or "{}")
            except Exception:
                meta = {}
            resultado.append(
                {
                    "id": campos.get("evento_id") or entry_id,
                    "stream_id": entry_id,
                    "diagrama_id": campos.get("diagrama_id") or str(diagrama_id),
                    "usuario_id": campos.get("usuario_id") or None,
                    "origen": campos.get("origen") or "sistema",
                    "accion": campos.get("accion") or "EVENTO",
                    "resumen": campos.get("resumen") or "",
                    "fecha_iso": campos.get("fecha_iso") or "",
                    "metadatos": meta,
                    "fuente_almacen": "redis_streams",
                }
            )
        return resultado
    except Exception as exc:
        logger.debug("Error leyendo Redis Stream (%s), usando PostgreSQL.", exc)
        return None
