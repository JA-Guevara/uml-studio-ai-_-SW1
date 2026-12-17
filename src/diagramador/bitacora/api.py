"""API pública de bitacora (PAQ-07): ÚNICA puerta para otras apps.

La bitácora escribe escuchando las señales públicas de las otras apps
(infrastructure/receptores.py); aquí solo se exponen lecturas.
"""
from __future__ import annotations

from diagramador.bitacora.infrastructure.consultas import (
    actividad_global_diagramas,
    actividad_reciente_diagrama,
)

__all__ = ["actividad_global_diagramas", "actividad_reciente_diagrama"]
