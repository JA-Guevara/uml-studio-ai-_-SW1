"""Pruebas optativas de conectividad real: exclusivamente consultas de lectura."""
import os

import psycopg
import pytest

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_EXTERNAL_PROBES") != "1", reason="Requiere autorización explícita para consultar la VM"
)


def test_postgresql_conexion_solo_lectura():
    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("No se ha configurado PostgreSQL")
    try:
        with psycopg.connect(url, connect_timeout=5, autocommit=True) as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("SELECT 1")
                assert cursor.fetchone() == (1,)
                cursor.execute("SELECT EXISTS(SELECT 1 FROM pg_available_extensions WHERE name = 'vector')")
                assert isinstance(cursor.fetchone()[0], bool)
    except (psycopg.Error, ValueError):
        pytest.fail("No fue posible completar la conexión PostgreSQL de solo lectura.", pytrace=False)


@pytest.mark.skipif(os.getenv("RUN_PGVECTOR_PROBE") != "1", reason="Solo después de aplicar la migración aprobada")
def test_pgvector_instalado_y_distancia_coseno():
    url = os.getenv("DATABASE_URL")
    if not url:
        pytest.skip("No se ha configurado PostgreSQL")
    try:
        with psycopg.connect(url, connect_timeout=5, autocommit=True) as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("SELECT 1 - ('[1,0]'::vector <=> '[1,0]'::vector)")
                assert cursor.fetchone()[0] == pytest.approx(1.0)
                cursor.execute("SELECT EXISTS(SELECT 1 FROM information_schema.columns WHERE table_name = 'asistente_ia_conocimiento' AND column_name = 'embedding_vector')")
                assert cursor.fetchone()[0], "La columna pgvector aún no existe"
    except (psycopg.Error, ValueError):
        pytest.fail("pgvector no está disponible para ejecutar una consulta de lectura.", pytrace=False)
