"""Cambio de contraseña del usuario autenticado, respetando el limitador existente."""
from django.contrib.auth.password_validation import validate_password

from diagramador.autenticacion.domain.reglas import normalizar_correo
from diagramador.autenticacion.features.iniciar_sesion.services import AutenticacionService


def cambiar_password(usuario, actual: str, nueva: str, *, request=None) -> None:
    verificado = AutenticacionService().autenticar(request, normalizar_correo(usuario.correo), actual)
    validate_password(nueva, user=verificado)
    verificado.set_password(nueva)
    verificado.save(update_fields=["password"])
