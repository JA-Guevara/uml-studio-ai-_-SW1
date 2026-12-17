"""Errores de dominio del paquete generacion (PAQ-06)."""
from __future__ import annotations


class ErrorGeneracion(Exception):
    """Error base de generación de código."""


class PermisoGeneracionDenegado(ErrorGeneracion):
    """El usuario no tiene acceso al diagrama para generar código."""


class ModeloInvalidoParaGenerar(ErrorGeneracion):
    """El modelo UML contiene errores bloqueantes (p. ej. sin clases o ciclos de herencia)."""
