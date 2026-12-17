"""Datos que viajan entre capas en autenticacion. Python puro: sin Django."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class DatosRegistro:
    """Datos de entrada del registro (CU01); la contraseña no aparece en repr ni logs."""

    nombre: str
    correo: str
    password: str = field(repr=False)
