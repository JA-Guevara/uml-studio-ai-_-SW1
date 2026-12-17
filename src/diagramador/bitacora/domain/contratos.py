"""Contratos puros del paquete bitacora (PAQ-07)."""
from __future__ import annotations

from dataclasses import dataclass, field

ORIGENES_VALIDOS = ("ui", "ia", "xmi", "colaboracion", "generacion", "sistema")


@dataclass(frozen=True, slots=True)
class EventoBitacoraDTO:
    id: str
    diagrama_id: str
    usuario_id: str | None
    origen: str
    accion: str
    resumen: str
    fecha_iso: str
    metadatos: dict = field(default_factory=dict)
    fuente_almacen: str = "postgresql"
