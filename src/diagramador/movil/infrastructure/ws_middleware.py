"""Middleware ASGI para WebSockets: acepta Bearer móvil sin Origin y conserva la seguridad web."""
from __future__ import annotations

from channels.auth import AuthMiddlewareStack
from channels.db import database_sync_to_async
from channels.security.websocket import AllowedHostsOriginValidator
from django.contrib.auth.models import AnonymousUser

from diagramador.movil.domain.reglas import extraer_token_bearer
from diagramador.movil.infrastructure.autenticacion_token import autenticar_token_crudo


def _leer_cabecera(scope: dict, nombre: bytes) -> str | None:
    for clave, valor in scope.get("headers") or ():
        if clave.lower() == nombre:
            try:
                return valor.decode("latin-1")
            except Exception:
                return None
    return None


@database_sync_to_async
def _resolver_usuario_por_token(token_crudo: str):
    resultado = autenticar_token_crudo(token_crudo)
    if resultado is None:
        return AnonymousUser()
    return resultado[0]


class TokenOOrigenWebSocketMiddleware:
    """Rutea conexiones WebSocket con `Authorization: Bearer` al flujo móvil y el resto al stack web.

    - Con `Authorization: Bearer`: no exige cabecera `Origin` (clientes nativos como Flutter no la envían
      por defecto y un navegador malicioso no puede inyectar `Authorization` en CSWSH); valida el token
      y, si es inválido/revocado, asigna `AnonymousUser` (los consumers cierran con 4403).
    - Sin `Authorization: Bearer`: delega exactamente en `AllowedHostsOriginValidator(AuthMiddlewareStack(...))`,
      manteniendo intacta la protección de sesiones y cookies de la web.
    """

    def __init__(self, inner) -> None:
        self.inner = inner
        self._stack_web = AllowedHostsOriginValidator(AuthMiddlewareStack(inner))

    async def __call__(self, scope, receive, send):
        auth_header = _leer_cabecera(scope, b"authorization")
        token_crudo = extraer_token_bearer(auth_header)
        if token_crudo is not None:
            scope = dict(scope)
            scope["user"] = await _resolver_usuario_por_token(token_crudo)
            # Un Bearer revocado no autoriza datos ni acciones de ningún canal
            # móvil ya abierto (notificaciones, colaboración o asistente IA).
            cerrado = False

            async def validar_vigencia() -> bool:
                nonlocal cerrado
                if cerrado:
                    return False
                vigente = await _resolver_usuario_por_token(token_crudo)
                if cerrado:
                    return False
                if not vigente.is_authenticated or vigente.pk != scope["user"].pk:
                    cerrado = True
                    await send({"type": "websocket.close", "code": 4401})
                    return False
                return True

            async def enviar_validado(evento):
                if cerrado:
                    return
                if evento.get("type") == "websocket.send" and not await validar_vigencia():
                    return
                if not cerrado:
                    await send(evento)

            async def recibir_validado():
                if cerrado:
                    return {"type": "websocket.disconnect", "code": 4401}
                evento = await receive()
                if evento.get("type") == "websocket.receive" and not await validar_vigencia():
                    return {"type": "websocket.disconnect", "code": 4401}
                return evento

            return await self.inner(scope, recibir_validado, enviar_validado)
        return await self._stack_web(scope, receive, send)
