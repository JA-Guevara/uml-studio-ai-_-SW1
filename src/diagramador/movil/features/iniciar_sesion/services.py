"""Servicio de autenticación por token móvil (reutiliza bloqueo por intentos de autenticacion)."""
from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from diagramador.autenticacion import api as auth_api
from diagramador.movil.infrastructure.models import TokenMovil
from diagramador.movil.infrastructure.autenticacion_token import (
    emitir_token_movil,
    revocar_token_movil,
)


def iniciar_sesion_movil(request, *, correo: str, password: str, dispositivo: str = "") -> dict:
    usuario = auth_api.verificar_credenciales(correo, password, request=request)
    token_crudo, instancia = emitir_token_movil(usuario, dispositivo=dispositivo)
    return {
        "token": token_crudo,
        "tipo": "Bearer",
        "expira_en": instancia.expira_en.isoformat(),
        "dispositivo": instancia.dispositivo,
        "usuario": auth_api.datos_publicos(usuario),
        "actualizado_en": timezone.now().isoformat(),
    }


def cerrar_sesion_movil(token_instancia) -> dict:
    revocar_token_movil(token_instancia)
    return {
        "ok": True,
        "mensaje": "Sesión móvil cerrada y token revocado.",
        "actualizado_en": timezone.now().isoformat(),
    }


def obtener_perfil_movil(usuario, token_instancia) -> dict:
    return {
        "usuario": auth_api.datos_publicos(usuario),
        "expira_en": token_instancia.expira_en.isoformat(),
        "dispositivo": token_instancia.dispositivo,
        "actualizado_en": timezone.now().isoformat(),
    }


def salud_movil() -> dict:
    return {"ok": True}


@transaction.atomic
def cambiar_password_movil(request, usuario, actual: str, nueva: str) -> dict:
    auth_api.cambiar_password_propio(usuario, actual, nueva, request=request)
    TokenMovil.objects.filter(usuario_id=usuario.id).update(revocado=True)
    return {"ok": True, "mensaje": "Contraseña actualizada. Ingresa nuevamente.", "actualizado_en": timezone.now().isoformat()}
