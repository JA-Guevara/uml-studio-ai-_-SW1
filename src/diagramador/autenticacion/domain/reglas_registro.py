"""Reglas propias del registro, independientes de Django."""
from __future__ import annotations

from .errores import DatosRegistroInvalidos

LONGITUD_MIN_NOMBRE = 2
LONGITUD_MAX_NOMBRE = 120
LONGITUD_MAX_CORREO = 254


def normalizar_correo(correo: str) -> str:
    """Devuelve la forma canónica del correo para guardar y comparar."""
    if not correo:
        return ""
    return correo.strip().lower()


def normalizar_nombre(nombre: str) -> str:
    """Quita espacios de bordes y espacios repetidos."""
    if not nombre:
        return ""
    return " ".join(nombre.split())


def validar_nombre(nombre: str) -> str:
    """Aplica la regla de longitud del nombre y devuelve el nombre normalizado."""
    nombre_normalizado = normalizar_nombre(nombre)
    if not (LONGITUD_MIN_NOMBRE <= len(nombre_normalizado) <= LONGITUD_MAX_NOMBRE):
        raise DatosRegistroInvalidos(
            "nombre",
            f"El nombre debe tener entre {LONGITUD_MIN_NOMBRE} y "
            f"{LONGITUD_MAX_NOMBRE} caracteres.",
        )
    return nombre_normalizado


def validar_confirmacion(password: str, confirmacion: str) -> None:
    """Compara contraseña y confirmación; lanza si no coinciden."""
    if password != confirmacion:
        raise DatosRegistroInvalidos("confirmacion", "Las contraseñas no coinciden.")
