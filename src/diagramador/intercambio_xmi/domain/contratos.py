"""Contratos puros del paquete intercambio_xmi (PAQ-05)."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class ResultadoImportacionXMI:
    titulo: str
    modelo: dict
    total_clases: int
    total_relaciones: int
    total_notas: int
    advertencias: list[str] = field(default_factory=list)
