"""Prueba Redis optativa; PING no crea, elimina ni modifica claves."""
import os

import pytest
import redis

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_EXTERNAL_PROBES") != "1", reason="Requiere autorización explícita para consultar la VM"
)


def test_redis_ping_sin_escribir():
    url = os.getenv("REDIS_URL")
    if not url:
        pytest.skip("Redis no configurado")
    try:
        with redis.Redis.from_url(url, socket_connect_timeout=5, socket_timeout=5) as cliente:
            assert cliente.ping() is True
    except (redis.RedisError, ValueError):
        pytest.fail("Redis no respondió a PING.", pytrace=False)
