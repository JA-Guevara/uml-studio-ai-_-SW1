"""Errores del dominio de autenticación; sin imports de Django."""
from __future__ import annotations


class ErrorAutenticacion(Exception):
    """Base de los errores del módulo; guarda un mensaje legible para el usuario."""

    mensaje_por_defecto: str = "No se pudo completar la operación."

    def __init__(self, mensaje: str | None = None) -> None:
        self.mensaje = mensaje or self.mensaje_por_defecto
        super().__init__(self.mensaje)


class DatosRegistroInvalidos(ErrorAutenticacion):
    """Dato de registro fuera de regla (CU01, flujo 4a)."""

    def __init__(self, campo: str, mensaje: str) -> None:
        self.campo = campo
        super().__init__(mensaje)


class CorreoYaRegistrado(ErrorAutenticacion):
    """El correo ya tiene cuenta (CU01, flujo 5a)."""

    mensaje_por_defecto = "Ese correo ya está registrado. ¿Quieres iniciar sesión?"


class CredencialesInvalidas(ErrorAutenticacion):
    """Correo o contraseña incorrectos, sin revelar cuál falló (CU02, flujo 3a)."""

    mensaje_por_defecto = "Correo o contraseña incorrectos."


class AccesoBloqueado(ErrorAutenticacion):
    """Demasiados intentos fallidos (CU02, flujo 3b)."""

    def __init__(self, minutos: int) -> None:
        self.minutos = minutos
        super().__init__(
            f"Demasiados intentos fallidos. Vuelve a intentarlo en {minutos} minutos."
        )
