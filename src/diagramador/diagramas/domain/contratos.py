"""Contratos de datos que viajan entre capas en diagramas. Python puro."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


@dataclass(frozen=True)
class DatosCrearDiagrama:
    titulo: str
    descripcion: str = ""
    plantilla: str = "vacio"


@dataclass(frozen=True)
class HallazgoValidacion:
    codigo: str
    severidad: Literal["error", "advertencia", "sugerencia"]
    mensaje: str
    explicacion: str
    sugerencia: str
    elemento_id: str | None = None
    elemento_nombre: str | None = None

    def a_dict(self) -> dict:
        return {
            "codigo": self.codigo,
            "severidad": self.severidad,
            "mensaje": self.mensaje,
            "explicacion": self.explicacion,
            "sugerencia": self.sugerencia,
            "elemento_id": self.elemento_id,
            "elemento_nombre": self.elemento_nombre,
        }


@dataclass(frozen=True)
class ResultadoValidacion:
    valido: bool
    puntaje: int
    hallazgos: list[HallazgoValidacion] = field(default_factory=list)

    @property
    def total_errores(self) -> int:
        return sum(1 for h in self.hallazgos if h.severidad == "error")

    @property
    def total_advertencias(self) -> int:
        return sum(1 for h in self.hallazgos if h.severidad == "advertencia")

    def a_dict(self) -> dict:
        return {
            "valido": self.valido,
            "puntaje": self.puntaje,
            "total_errores": self.total_errores,
            "total_advertencias": self.total_advertencias,
            "hallazgos": [h.a_dict() for h in self.hallazgos],
        }


@dataclass(frozen=True)
class DiferenciaClase:
    nombre: str
    atributos_agregados: list[str] = field(default_factory=list)
    atributos_eliminados: list[str] = field(default_factory=list)
    metodos_agregados: list[str] = field(default_factory=list)
    metodos_eliminados: list[str] = field(default_factory=list)
    cambios_detalle: list[str] = field(default_factory=list)

    def a_dict(self) -> dict:
        return {
            "nombre": self.nombre,
            "atributos_agregados": self.atributos_agregados,
            "atributos_eliminados": self.atributos_eliminados,
            "metodos_agregados": self.metodos_agregados,
            "metodos_eliminados": self.metodos_eliminados,
            "cambios_detalle": self.cambios_detalle,
        }


@dataclass(frozen=True)
class DiferenciaVersiones:
    clases_agregadas: list[str] = field(default_factory=list)
    clases_eliminadas: list[str] = field(default_factory=list)
    clases_modificadas: list[DiferenciaClase] = field(default_factory=list)
    relaciones_agregadas: list[str] = field(default_factory=list)
    relaciones_eliminadas: list[str] = field(default_factory=list)
    notas_cambiadas: int = 0

    @property
    def hay_cambios(self) -> bool:
        return bool(
            self.clases_agregadas
            or self.clases_eliminadas
            or self.clases_modificadas
            or self.relaciones_agregadas
            or self.relaciones_eliminadas
            or self.notas_cambiadas
        )

    def a_dict(self) -> dict:
        return {
            "hay_cambios": self.hay_cambios,
            "clases_agregadas": self.clases_agregadas,
            "clases_eliminadas": self.clases_eliminadas,
            "clases_modificadas": [c.a_dict() for c in self.clases_modificadas],
            "relaciones_agregadas": self.relaciones_agregadas,
            "relaciones_eliminadas": self.relaciones_eliminadas,
            "notas_cambiadas": self.notas_cambiadas,
        }
