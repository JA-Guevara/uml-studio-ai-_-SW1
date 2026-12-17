"""Regresión del timeout de transporte; no abre conexiones a Redis."""

import pytest
from channels_redis.utils import create_pool

from diagramador.config.settings.redis_channels import host_redis_channels


@pytest.mark.parametrize(
    ("query", "timeout"),
    [("", 20.0), ("?socket_timeout=", 20.0), ("?socket_timeout=5", 20.0), ("?socket_timeout=45", 45.0)],
)
def test_channels_tiene_margen_para_espera_bloqueante(query, timeout):
    pool = create_pool(host_redis_channels(f"redis://localhost/0{query}"))
    assert pool.connection_kwargs["socket_timeout"] == timeout
    assert pool.connection_kwargs["socket_connect_timeout"] == 5.0


def test_channels_preserva_tls_base_y_otros_parametros():
    original = "rediss://localhost/2?socket_timeout=5&health_check_interval=30&socket_connect_timeout=8"
    pool = create_pool(host_redis_channels(original))
    assert pool.connection_kwargs["db"] == 2
    assert pool.connection_kwargs["socket_timeout"] == 20.0
    assert pool.connection_kwargs["socket_connect_timeout"] == 8.0
    assert pool.connection_kwargs["health_check_interval"] == 30
