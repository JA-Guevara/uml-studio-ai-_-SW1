"""Emisión, verificación, revocación y autenticador HttpBearer para Django Ninja."""
from __future__ import annotations

from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from ninja.security import HttpBearer

from diagramador.movil.domain.reglas import (
    DIAS_VIGENCIA_DEFECTO,
    calcular_vencimiento,
    generar_token_crudo,
    hash_token,
    normalizar_dispositivo,
    token_esta_vigente,
)
from diagramador.movil.infrastructure.models import TokenMovil


def emitir_token_movil(usuario, dispositivo: str = "") -> tuple[str, TokenMovil]:
    """Crea un token nuevo para el dispositivo y devuelve (token_crudo_una_vez, instancia)."""
    ahora = timezone.now()
    dias = int(getattr(settings, "TOKEN_MOVIL_DIAS", DIAS_VIGENCIA_DEFECTO))
    crudo = generar_token_crudo()
    instancia = TokenMovil.objects.create(
        usuario=usuario,
        token_hash=hash_token(crudo),
        dispositivo=normalizar_dispositivo(dispositivo),
        creado_en=ahora,
        expira_en=calcular_vencimiento(ahora, dias=dias),
        ultimo_uso=ahora,
    )
    return crudo, instancia


def autenticar_token_crudo(token_crudo: str):
    """Valida el token Bearer (SHA-256, vigente, no revocado y usuario activo)."""
    if not token_crudo or len(token_crudo) > 256:
        return None
    digest = hash_token(token_crudo)
    instancia = (
        TokenMovil.objects.select_related("usuario")
        .filter(token_hash=digest)
        .first()
    )
    if instancia is None:
        return None
    ahora = timezone.now()
    if not token_esta_vigente(expira_en=instancia.expira_en, revocado=instancia.revocado, ahora=ahora):
        return None
    usuario = instancia.usuario
    if not getattr(usuario, "is_active", False):
        return None
    if instancia.ultimo_uso is None or (ahora - instancia.ultimo_uso) >= timedelta(seconds=60):
        TokenMovil.objects.filter(pk=instancia.pk).update(ultimo_uso=ahora)
        instancia.ultimo_uso = ahora
    return usuario, instancia


def revocar_token_movil(token_instancia: TokenMovil | None) -> bool:
    """Marca un token como revocado (cierre de sesión móvil)."""
    if token_instancia is None:
        return False
    TokenMovil.objects.filter(pk=token_instancia.pk, revocado=False).update(revocado=True)
    token_instancia.revocado = True
    return True


class AutenticacionBearerMovil(HttpBearer):
    """Lee `Authorization: Bearer <token>` y adjunta `request.token_movil`."""

    def authenticate(self, request, token: str):
        resultado = autenticar_token_crudo(token)
        if resultado is None:
            return None
        usuario, instancia = resultado
        request.token_movil = instancia
        return usuario
