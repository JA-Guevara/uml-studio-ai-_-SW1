"""Entrada HTTP del cierre de sesión (LoginUI.cerrarSesion())."""
from __future__ import annotations

from django.conf import settings
from django.contrib import messages
from django.shortcuts import redirect, resolve_url
from django.views import View

from ..iniciar_sesion.services import AutenticacionService


class CerrarSesionView(View):
    """Cierra la sesión solo por POST; GET responde 405 automáticamente."""

    http_method_names = ["post"]

    def post(self, request):
        """flush() de la sesión, mensaje de confirmación y vuelta al login."""
        AutenticacionService().cerrar_sesion(request)
        messages.info(request, "Sesión cerrada.")
        return redirect(resolve_url(settings.LOGOUT_REDIRECT_URL))
