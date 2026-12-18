"""Gestor de bloqueos por elemento (Redis con TTL y respaldo en caché Django).

Impide que dos colaboradores pisen simultáneamente la misma clase UML.
Si Redis está deshabilitado o no responde, degrada limpiamente a `django.core.cache`.
"""
from __future__ import annotations

import json
import time

from django.conf import settings
from django.core.cache import cache

_cliente_redis = None
_redis_probado = False


def _obtener_redis():
    global _cliente_redis, _redis_probado
    if not getattr(settings, "REDIS_ENABLED", False):
        return None
    if _redis_probado:
        return _cliente_redis
    _redis_probado = True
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


def _reiniciar_cliente_redis(cliente=None) -> None:
    """Utilidad para pruebas con fakeredis o reinicio de conexión."""
    global _cliente_redis, _redis_probado
    _cliente_redis = cliente
    _redis_probado = cliente is not None


def _prefijo() -> str:
    return getattr(settings, "REDIS_KEY_PREFIX", "diagramador")


def _ttl() -> int:
    return int(getattr(settings, "BLOQUEO_TTL_SEGUNDOS", 60))


def _clave_elemento(diagrama_id, elemento_id: str) -> str:
    return f"{_prefijo()}:lock:{diagrama_id}:{elemento_id}"


def _clave_indice(diagrama_id) -> str:
    return f"{_prefijo()}:locks_idx:{diagrama_id}"


def adquirir_bloqueo(
    diagrama_id,
    elemento_id: str,
    usuario_id: str,
    nombre: str,
    ttl_segundos: int | None = None,
    color: str = "",
) -> tuple[bool, dict]:
    """Intenta adquirir o renovar el bloqueo de `elemento_id`.

    Devuelve `(adquirido, info_bloqueo_vigente)`.
    """
    ttl = ttl_segundos or _ttl()
    ahora = time.time()
    nuevo = {
        "elemento_id": str(elemento_id),
        "usuario_id": str(usuario_id),
        "nombre": str(nombre),
        "color": str(color or ""),
        "expira_en": round(ahora + ttl, 2),
    }

    cli = _obtener_redis()
    if cli is not None:
        try:
            clave = _clave_elemento(diagrama_id, elemento_id)
            # Comparación y escritura atómicas: dos peticiones no pueden adquirir a la vez.
            resultado = cli.eval(
                """
                local actual = redis.call('GET', KEYS[1])
                if actual and cjson.decode(actual).usuario_id ~= ARGV[1] then
                    return {0, actual}
                end
                redis.call('SET', KEYS[1], ARGV[2], 'EX', ARGV[3])
                redis.call('SADD', KEYS[2], ARGV[4])
                redis.call('EXPIRE', KEYS[2], ARGV[5])
                return {1, ARGV[2]}
                """,
                2, clave, _clave_indice(diagrama_id), str(usuario_id),
                json.dumps(nuevo), ttl, str(elemento_id), max(ttl * 4, 300),
            )
            return bool(resultado[0]), json.loads(resultado[1])
        except Exception:
            pass

    # Respaldo en caché de Django (LocMem en desarrollo/test)
    clave_mapa = _clave_indice(diagrama_id)
    mapa: dict[str, dict] = cache.get(clave_mapa) or {}
    mapa = {k: v for k, v in mapa.items() if v.get("expira_en", 0) > ahora}
    actual = mapa.get(str(elemento_id))
    if actual and actual.get("usuario_id") != str(usuario_id):
        cache.set(clave_mapa, mapa, timeout=max(ttl * 4, 300))
        return False, actual
    mapa[str(elemento_id)] = nuevo
    cache.set(clave_mapa, mapa, timeout=max(ttl * 4, 300))
    return True, nuevo


def liberar_bloqueo(diagrama_id, elemento_id: str, usuario_id: str | None = None) -> bool:
    """Libera un bloqueo si pertenece al usuario (o siempre si usuario_id es None)."""
    cli = _obtener_redis()
    if cli is not None:
        try:
            clave = _clave_elemento(diagrama_id, elemento_id)
            return bool(cli.eval(
                """
                local actual = redis.call('GET', KEYS[1])
                if not actual then
                    redis.call('SREM', KEYS[2], ARGV[2])
                    return 0
                end
                if ARGV[1] ~= '' and cjson.decode(actual).usuario_id ~= ARGV[1] then
                    return 0
                end
                redis.call('DEL', KEYS[1])
                redis.call('SREM', KEYS[2], ARGV[2])
                return 1
                """,
                2, clave, _clave_indice(diagrama_id),
                str(usuario_id) if usuario_id is not None else "", str(elemento_id),
            ))
        except Exception:
            pass

    clave_mapa = _clave_indice(diagrama_id)
    mapa: dict[str, dict] = cache.get(clave_mapa) or {}
    actual = mapa.get(str(elemento_id))
    if not actual:
        return False
    if usuario_id is not None and actual.get("usuario_id") != str(usuario_id):
        return False
    mapa.pop(str(elemento_id), None)
    cache.set(clave_mapa, mapa, timeout=300)
    return True


def liberar_todos_de_usuario(diagrama_id, usuario_id: str) -> list[str]:
    """Libera todos los bloqueos que mantenía un usuario al desconectarse."""
    bloqueos = listar_bloqueos(diagrama_id)
    liberados: list[str] = []
    for elem_id, info in bloqueos.items():
        if info.get("usuario_id") == str(usuario_id):
            if liberar_bloqueo(diagrama_id, elem_id, usuario_id=usuario_id):
                liberados.append(elem_id)
    return liberados


def obtener_bloqueo(diagrama_id, elemento_id: str) -> dict | None:
    ahora = time.time()
    cli = _obtener_redis()
    if cli is not None:
        try:
            raw = cli.get(_clave_elemento(diagrama_id, elemento_id))
            return json.loads(raw) if raw else None
        except Exception:
            pass

    mapa: dict[str, dict] = cache.get(_clave_indice(diagrama_id)) or {}
    info = mapa.get(str(elemento_id))
    if info and info.get("expira_en", 0) > ahora:
        return info
    return None


def listar_bloqueos(diagrama_id) -> dict[str, dict]:
    ahora = time.time()
    cli = _obtener_redis()
    if cli is not None:
        try:
            indice = cli.smembers(_clave_indice(diagrama_id)) or set()
            resultado: dict[str, dict] = {}
            expirados: list[str] = []
            for elem_id in indice:
                raw = cli.get(_clave_elemento(diagrama_id, elem_id))
                if raw:
                    resultado[str(elem_id)] = json.loads(raw)
                else:
                    expirados.append(elem_id)
            if expirados:
                cli.srem(_clave_indice(diagrama_id), *expirados)
            return resultado
        except Exception:
            pass

    clave_mapa = _clave_indice(diagrama_id)
    mapa: dict[str, dict] = cache.get(clave_mapa) or {}
    vigentes = {k: v for k, v in mapa.items() if v.get("expira_en", 0) > ahora}
    if len(vigentes) != len(mapa):
        cache.set(clave_mapa, vigentes, timeout=300)
    return vigentes
