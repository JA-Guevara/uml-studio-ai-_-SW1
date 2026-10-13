"""Caso de uso de acceso y salida («control» AutenticacionCtr)."""
from __future__ import annotations

from django.contrib.auth import authenticate, login, logout

from diagramador.autenticacion.domain.errores import (
    AccesoBloqueado,
    CredencialesInvalidas,
)
from diagramador.autenticacion.domain.reglas_acceso import MINUTOS_BLOQUEO
from diagramador.autenticacion.infrastructure.intentos_acceso import RegistroIntentos


class AutenticacionService:
    """Autentica, crea y cierra la sesión (CU02)."""

    def __init__(self, intentos: RegistroIntentos | None = None) -> None:
        self._intentos = intentos or RegistroIntentos()

    def autenticar(self, request, correo: str, password: str):
        """Verifica bloqueo y credenciales; cuenta fallos y limpia al acertar."""
        if self._intentos.esta_bloqueado(correo):
            raise AccesoBloqueado(MINUTOS_BLOQUEO)
        usuario = authenticate(request, correo=correo, password=password)
        if usuario is None:
            self._intentos.registrar_fallo(correo)
            raise CredencialesInvalidas()
        self._intentos.limpiar(correo)
        return usuario

    def crear_sesion(self, request, usuario) -> None:
        """login(): nueva clave de sesión en django_session (sin fijación)."""
        login(request, usuario)

    def iniciar_sesion(self, request, correo: str, password: str):
        """Lo que llama la vista: autenticar + crear_sesion."""
        usuario = self.autenticar(request, correo, password)
        self.crear_sesion(request, usuario)
        return usuario

    def cerrar_sesion(self, request) -> None:
        """logout(): flush() borra la fila de django_session."""
        logout(request)
