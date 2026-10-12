"""Reglas de acceso y bloqueo temporal, sin imports de Django."""
from __future__ import annotations

MAX_INTENTOS_FALLIDOS = 5
MINUTOS_BLOQUEO = 15


def debe_bloquearse(intentos_fallidos: int) -> bool:
    """Decide el bloqueo sin saber dónde se cuentan los intentos."""
    return intentos_fallidos >= MAX_INTENTOS_FALLIDOS
