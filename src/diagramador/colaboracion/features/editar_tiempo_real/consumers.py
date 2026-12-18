"""Consumidor WebSocket (Django Channels) para presencia, cursores, bloqueos y sync."""
from __future__ import annotations

import math
import time

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from diagramador.colaboracion.domain.reglas import color_para_usuario
from diagramador.colaboracion.features.editar_tiempo_real import services

_TTL_VERIFICACION_ACCESO_S = 10.0


class DiagramaColaboracionConsumer(AsyncJsonWebsocketConsumer):
    """Sala colaborativa autenticada y validada por rol para un diagrama UML."""

    async def connect(self) -> None:
        self.diagrama_id = str(self.scope["url_route"]["kwargs"]["diagrama_id"])
        self.grupo = f"diagrama_{self.diagrama_id.replace('-', '')}"
        self.usuario = self.scope.get("user")

        rol = await database_sync_to_async(services.verificar_acceso_ws)(
            self.usuario, self.diagrama_id
        )
        if not rol:
            await self.close(code=4403)
            return

        self.rol = rol
        self.puede_editar = rol in {"propietario", "editor"}
        self.usuario_id = str(self.usuario.id)
        self.color = color_para_usuario(self.usuario_id)
        self.nombre = getattr(self.usuario, "nombre", "") or getattr(
            self.usuario, "correo", "Usuario"
        )
        self._ultimo_check_acceso = time.monotonic()

        await self.channel_layer.group_add(self.grupo, self.channel_name)
        await self.accept()

        conectados = await database_sync_to_async(services.registrar_presencia)(
            self.diagrama_id, self.usuario, self.rol, channel_name=self.channel_name
        )
        bloqueos = await database_sync_to_async(services.snapshot_bloqueos)(self.diagrama_id)

        await self.channel_layer.group_send(
            self.grupo,
            {
                "type": "presencia.actualizada",
                "conectados": conectados,
                "bloqueos": bloqueos,
            },
        )

    async def disconnect(self, close_code: int) -> None:
        if not hasattr(self, "usuario_id"):
            return
        conectados = await database_sync_to_async(services.eliminar_presencia)(
            self.diagrama_id, self.usuario_id, channel_name=self.channel_name
        )
        sigue_activo = any(str(p.get("usuario_id")) == self.usuario_id for p in conectados)
        if not sigue_activo:
            liberados = await database_sync_to_async(services.liberar_al_desconectar)(
                self.diagrama_id, self.usuario_id
            )
            for elem_id in liberados:
                await self.channel_layer.group_send(
                    self.grupo,
                    {
                        "type": "elemento.desbloqueado",
                        "elemento_id": elem_id,
                        "usuario_id": self.usuario_id,
                    },
                )
        bloqueos = await database_sync_to_async(services.snapshot_bloqueos)(self.diagrama_id)
        await self.channel_layer.group_send(
            self.grupo,
            {
                "type": "presencia.actualizada",
                "conectados": conectados,
                "bloqueos": bloqueos,
            },
        )
        await self.channel_layer.group_discard(self.grupo, self.channel_name)

    async def receive_json(self, content: dict, **kwargs) -> None:
        if not isinstance(content, dict) or not isinstance(content.get("tipo"), str):
            await self.send_json({"tipo": "ERROR", "mensaje": "Mensaje WebSocket inválido."})
            return
        tipo = content["tipo"].upper()

        if tipo == "CURSOR":
            if not await self._refrescar_acceso(forzar=False):
                return
            try:
                x, y = float(content.get("x", 0)), float(content.get("y", 0))
                if not math.isfinite(x) or not math.isfinite(y):
                    raise ValueError
            except (TypeError, ValueError, OverflowError):
                await self.send_json({"tipo": "ERROR", "mensaje": "Coordenadas inválidas."})
                return
            await self.channel_layer.group_send(
                self.grupo,
                {
                    "type": "cursor.movido",
                    "usuario_id": self.usuario_id,
                    "nombre": self.nombre,
                    "color": self.color,
                    "rol": self.rol,
                    "x": x,
                    "y": y,
                },
            )
            return

        if tipo == "PING_PRESENCIA":
            if not await self._refrescar_acceso(forzar=True):
                return
            conectados = await database_sync_to_async(services.registrar_presencia)(
                self.diagrama_id, self.usuario, self.rol, channel_name=self.channel_name
            )
            bloqueos = await database_sync_to_async(services.snapshot_bloqueos)(self.diagrama_id)
            await super().send_json(
                {
                    "tipo": "PRESENCIA",
                    "conectados": conectados,
                    "bloqueos": bloqueos,
                }
            )
            return

        if not await self._refrescar_acceso(forzar=True):
            return

        if tipo == "LOCK_ELEMENT":
            if not self.puede_editar:
                await self.send_json(
                    {
                        "tipo": "BLOQUEO_RECHAZADO",
                        "elemento_id": content.get("elemento_id"),
                        "bloqueado_por": {"nombre": "Modo solo lectura"},
                    }
                )
                return
            elemento_id = str(content.get("elemento_id") or "")
            if not elemento_id:
                return
            ok, info = await database_sync_to_async(services.intentar_bloquear)(
                self.diagrama_id, elemento_id, self.usuario
            )
            if ok:
                await self.channel_layer.group_send(
                    self.grupo,
                    {
                        "type": "elemento.bloqueado",
                        "elemento_id": elemento_id,
                        "bloqueado_por": info,
                    },
                )
            else:
                await self.send_json(
                    {
                        "tipo": "BLOQUEO_RECHAZADO",
                        "elemento_id": elemento_id,
                        "bloqueado_por": info,
                    }
                )
            return

        if tipo == "UNLOCK_ELEMENT":
            elemento_id = str(content.get("elemento_id") or "")
            if not elemento_id:
                return
            liberado = await database_sync_to_async(services.desbloquear)(
                self.diagrama_id, elemento_id, self.usuario_id
            )
            if liberado:
                await self.channel_layer.group_send(
                    self.grupo,
                    {
                        "type": "elemento.desbloqueado",
                        "elemento_id": elemento_id,
                        "usuario_id": self.usuario_id,
                    },
                )

    # --- Handlers de eventos del grupo Channels ---
    async def presencia_actualizada(self, event: dict) -> None:
        await self.send_json(
            {
                "tipo": "PRESENCIA",
                "conectados": event.get("conectados", []),
                "bloqueos": event.get("bloqueos", {}),
            }
        )

    async def cursor_movido(self, event: dict) -> None:
        if event.get("usuario_id") == self.usuario_id:
            return
        if not await self._refrescar_acceso(forzar=False):
            return
        await super().send_json(
            {
                "tipo": "CURSOR",
                "usuario_id": event.get("usuario_id"),
                "nombre": event.get("nombre"),
                "color": event.get("color") or color_para_usuario(str(event.get("usuario_id") or "")),
                "rol": event.get("rol") or "",
                "x": event.get("x", 0),
                "y": event.get("y", 0),
            }
        )

    async def elemento_bloqueado(self, event: dict) -> None:
        await self.send_json(
            {
                "tipo": "ELEMENTO_BLOQUEADO",
                "elemento_id": event.get("elemento_id"),
                "bloqueado_por": event.get("bloqueado_por"),
            }
        )

    async def elemento_desbloqueado(self, event: dict) -> None:
        await self.send_json(
            {
                "tipo": "ELEMENTO_DESBLOQUEADO",
                "elemento_id": event.get("elemento_id"),
                "usuario_id": event.get("usuario_id"),
            }
        )

    async def _refrescar_acceso(self, *, forzar: bool = True) -> bool:
        ahora = time.monotonic()
        if not forzar and (ahora - getattr(self, "_ultimo_check_acceso", 0.0)) < _TTL_VERIFICACION_ACCESO_S:
            return True
        rol = await database_sync_to_async(services.verificar_acceso_ws)(self.usuario, self.diagrama_id)
        self._ultimo_check_acceso = ahora
        if not rol:
            await self.channel_layer.group_discard(self.grupo, self.channel_name)
            await self.close(code=4403)
            return False
        if rol != self.rol:
            if self.puede_editar and rol == "lector":
                liberados = await database_sync_to_async(services.liberar_al_desconectar)(self.diagrama_id, self.usuario_id)
                for elemento_id in liberados:
                    await self.channel_layer.group_send(self.grupo, {
                        "type": "elemento.desbloqueado", "elemento_id": elemento_id, "usuario_id": self.usuario_id,
                    })
            self.rol = rol
            self.puede_editar = rol in {"propietario", "editor"}
            await database_sync_to_async(services.registrar_presencia)(
                self.diagrama_id, self.usuario, rol, channel_name=self.channel_name
            )
        return True

    async def send_json(self, content, close=False):
        # Una sesión abierta no autoriza a recibir cambios después de retirar el acceso.
        if await self._refrescar_acceso(forzar=True):
            await super().send_json(content, close=close)

    async def diagrama_actualizado(self, event: dict) -> None:
        await self.send_json(
            {
                "tipo": "DIAGRAMA_ACTUALIZADO",
                "usuario_id": event.get("usuario_id"),
                "revision": event.get("revision"),
                "resumen": event.get("resumen"),
                "modelo": event.get("modelo"),
            }
        )
