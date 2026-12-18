"""Consumidor WebSocket para notificaciones e invitaciones en tiempo real por usuario."""
from __future__ import annotations

from channels.generic.websocket import AsyncJsonWebsocketConsumer

from diagramador.colaboracion.infrastructure.notificaciones_ws import grupo_notificaciones_usuario


class NotificacionesUsuarioConsumer(AsyncJsonWebsocketConsumer):
    """Suscribe al usuario autenticado a su canal personal de campanita."""

    async def connect(self) -> None:
        usuario = self.scope.get("user")
        if not usuario or not getattr(usuario, "is_authenticated", False):
            await self.close(code=4401)
            return
        self.grupo = grupo_notificaciones_usuario(usuario.id)
        await self.channel_layer.group_add(self.grupo, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code: int) -> None:
        if hasattr(self, "grupo"):
            await self.channel_layer.group_discard(self.grupo, self.channel_name)

    async def notificacion_nueva(self, event: dict) -> None:
        await self.send_json(
            {
                "tipo": "NOTIFICACION_NUEVA",
                "titulo": event.get("titulo", ""),
                "cuerpo": event.get("cuerpo", ""),
                "enlace": event.get("enlace", ""),
                "tipo_aviso": event.get("tipo_aviso", "invitacion"),
            }
        )
