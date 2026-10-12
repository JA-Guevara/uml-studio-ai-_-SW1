"""Comprueba Redis usando REDIS_URL de .env, sin crear ni modificar claves."""

from pathlib import Path
from urllib.parse import urlsplit

import pytest
from dotenv import dotenv_values
from redis import Redis
from redis.backoff import NoBackoff
from redis.exceptions import AuthenticationError, ConnectionError, RedisError, TimeoutError
from redis.retry import Retry


def test_redis_connection():
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if not env_path.is_file():
        pytest.fail("No existe Proyecto/.env.", pytrace=False)

    redis_url = dotenv_values(env_path).get("REDIS_URL")
    if not redis_url:
        pytest.fail("Define REDIS_URL en Proyecto/.env.", pytrace=False)

    failure_reason = None
    result = None
    try:
        parsed = urlsplit(redis_url)
        if parsed.scheme not in {"redis", "rediss"} or not parsed.hostname:
            failure_reason = "REDIS_URL debe tener formato redis:// o rediss:// con servidor"
        elif "<" in parsed.hostname or ">" in parsed.hostname:
            failure_reason = "REDIS_URL contiene un servidor de ejemplo"
        else:
            with Redis.from_url(
                redis_url,
                socket_connect_timeout=5,
                socket_timeout=5,
                retry=Retry(NoBackoff(), 0),
            ) as client:
                result = client.ping()
    except AuthenticationError:
        failure_reason = "credenciales rechazadas"
    except TimeoutError:
        failure_reason = "se agotó el tiempo de conexión o respuesta"
    except ConnectionError:
        failure_reason = "no se pudo conectar; revisa servidor, puerto y acceso de red"
    except RedisError:
        failure_reason = "Redis rechazó la operación PING"
    except ValueError:
        failure_reason = "REDIS_URL tiene un formato inválido"

    # Fuera del except para no mostrar excepciones con datos de la conexión.
    if failure_reason:
        pytest.fail(f"No se pudo comprobar Redis: {failure_reason}.", pytrace=False)

    assert result is True, "Redis no confirmó PING con PONG."
