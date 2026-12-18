"""Errores de dominio de la API móvil."""
from __future__ import annotations


class ErrorMovil(Exception):
    """Error base de la app movil."""


class TokenMovilInvalido(ErrorMovil):
    """Token inexistente, mal formado, vencido o revocado."""


class ParametroMovilInvalido(ErrorMovil):
    """Parámetro de consulta o entrada inválido (p. ej. fecha ?desde= mal formada)."""
