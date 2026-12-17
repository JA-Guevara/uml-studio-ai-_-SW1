"""Contratos de datos puros de colaboracion (PAQ-03)."""
from __future__ import annotations

from dataclasses import dataclass

ROLES_COLABORADOR = ("editor", "lector")
ROLES_VALIDOS = ("propietario", "editor", "lector")
ESTADOS_INVITACION = ("pendiente", "aceptada", "rechazada", "revocada", "expirada")
TIPOS_ENLACE = ("solo_lectura", "unirse_colaboracion")
TIPOS_NOTIFICACION = ("invitacion", "cambio_diagrama", "cambio_rol", "sistema")


@dataclass(frozen=True, slots=True)
class InfoBloqueo:
    elemento_id: str
    usuario_id: str
    nombre: str
    expira_en: float

    def a_dict(self) -> dict:
        return {
            "elemento_id": self.elemento_id,
            "usuario_id": self.usuario_id,
            "nombre": self.nombre,
            "expira_en": self.expira_en,
        }


@dataclass(frozen=True, slots=True)
class PresenciaParticipante:
    usuario_id: str
    nombre: str
    rol: str
    color: str

    def a_dict(self) -> dict:
        return {
            "usuario_id": self.usuario_id,
            "nombre": self.nombre,
            "rol": self.rol,
            "color": self.color,
        }
