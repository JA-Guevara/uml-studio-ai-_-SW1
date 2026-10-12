"""Prueba real de conexión usando DATABASE_URL de .env, sin migraciones."""

from pathlib import Path

import psycopg
import pytest
from dotenv import dotenv_values
from psycopg.conninfo import conninfo_to_dict


def test_postgresql_connection():
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if not env_path.is_file():
        pytest.fail("No existe Proyecto/.env.", pytrace=False)

    database_url = dotenv_values(env_path).get("DATABASE_URL")
    if not database_url:
        pytest.fail("Define DATABASE_URL en Proyecto/.env.", pytrace=False)

    failure_reason = None
    result = None
    try:
        parameters = conninfo_to_dict(database_url)
        host = parameters.get("host", "")
        if "<" in host or ">" in host:
            pytest.fail(
                "DATABASE_URL contiene un servidor de ejemplo; reemplázalo por el real.",
                pytrace=False,
            )
        parameters.setdefault("sslmode", "require")
        parameters["connect_timeout"] = 10
        with psycopg.connect(**parameters, prepare_threshold=None) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SET TRANSACTION READ ONLY")
                cursor.execute("SET LOCAL statement_timeout = '5s'")
                cursor.execute("SELECT 1")
                result = cursor.fetchone()
    except psycopg.Error as error:
        # No imprimir el error original: puede incluir datos de la conexión.
        if error.sqlstate in {"28000", "28P01"}:
            failure_reason = "credenciales rechazadas"
        elif "resolve" in str(error).lower() or "translate host" in str(error).lower():
            failure_reason = "no se pudo resolver el servidor por DNS"
        elif "timeout" in str(error).lower():
            failure_reason = "se agotó el tiempo de conexión o consulta"
        else:
            failure_reason = type(error).__name__

    # Fallar fuera del except evita mostrar la excepción original con datos de conexión.
    if failure_reason:
        pytest.fail(f"No se pudo consultar PostgreSQL: {failure_reason}.", pytrace=False)

    assert result == (1,), "PostgreSQL no devolvió el resultado esperado de SELECT 1."
