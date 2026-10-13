"""Conteo de intentos fallidos de acceso en la caché de Django (CU02 3b)."""
from __future__ import annotations

import hashlib

from django.core.cache import cache
from django.core.cache.backends.base import BaseCache

from diagramador.autenticacion.domain.reglas_acceso import (
    MINUTOS_BLOQUEO,
    debe_bloquearse,
)
from diagramador.autenticacion.domain.reglas_registro import normalizar_correo


class RegistroIntentos:
    """Cuenta fallos por correo; la clave lleva sha256 para no guardar el correo en claro."""

    PREFIJO = "autenticacion:intentos:"

    def __init__(self, cache_backend: BaseCache | None = None) -> None:
        self._cache = cache_backend or cache

    def _clave(self, correo: str) -> str:
        """Espacio de claves con hash del correo normalizado."""
        digesto = hashlib.sha256(normalizar_correo(correo).encode()).hexdigest()
        return f"{self.PREFIJO}{digesto}"

    def fallos(self, correo: str) -> int:
        """Intentos fallidos registrados para el correo."""
        return self._cache.get(self._clave(correo), 0)

    def registrar_fallo(self, correo: str) -> int:
        """Suma un fallo con expiración de bloqueo; devuelve el total."""
        clave = self._clave(correo)
        self._cache.add(clave, 0, timeout=MINUTOS_BLOQUEO * 60)
        return self._cache.incr(clave)

    def esta_bloqueado(self, correo: str) -> bool:
        """True cuando se alcanzó el máximo de intentos."""
        return debe_bloquearse(self.fallos(correo))

    def limpiar(self, correo: str) -> None:
        """Borra el contador tras un login correcto."""
        self._cache.delete(self._clave(correo))
