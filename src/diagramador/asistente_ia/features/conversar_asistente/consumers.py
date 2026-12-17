"""Consumidor WebSocket liviano para chat del asistente IA."""
from __future__ import annotations

import asyncio
import logging
import re
from threading import Event
from uuid import uuid4

from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from diagramador.asistente_ia.features.conversar_asistente import services
from diagramador.asistente_ia.domain.errores import ConsultaIACancelada, ErrorAsistenteIA
from diagramador.colaboracion import api as colaboracion_api

logger = logging.getLogger(__name__)


class AsistenteIAConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self) -> None:
        self._tarea = None
        self._cancelada = None
        self._stream_id = None
        self._cerrada = False
        self.diagrama_id = str(self.scope["url_route"]["kwargs"]["diagrama_id"])
        self.usuario = self.scope.get("user")
        if not self.usuario or not getattr(self.usuario, "is_authenticated", False):
            await self.close(code=4401)
            return
        autorizado = await database_sync_to_async(colaboracion_api.puede_ver)(
            self.usuario.id, self.diagrama_id
        )
        if not autorizado:
            await self.close(code=4403)
            return
        self.grupo = f"ia_{self.diagrama_id.replace('-', '')}"
        await self.channel_layer.group_add(self.grupo, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code: int) -> None:
        self._cerrada = True
        if self._cancelada:
            self._cancelada.set()
        if self._tarea and not self._tarea.done():
            self._tarea.cancel()
        if hasattr(self, "grupo"):
            await self.channel_layer.group_discard(self.grupo, self.channel_name)

    async def receive_json(self, content: dict, **kwargs) -> None:
        if not await self._verificar_acceso():
            return
        if not isinstance(content, dict):
            await self.send_json({"evento": "error", "error": "Escribe un mensaje válido."})
            return
        if content.get("tipo") == "cancelar":
            if self._cancelada and content.get("stream_id") == self._stream_id:
                self._cancelada.set()
                await self.send_json({"evento": "cancelando", "stream_id": self._stream_id})
            return
        stream_id = content.get("stream_id") or uuid4().hex
        if not isinstance(stream_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", stream_id):
            await self.send_json({"evento": "error", "error": "Identificador de solicitud inválido."})
            return
        if not isinstance(content.get("mensaje"), str):
            await self.send_json({"evento": "error", "stream_id": stream_id, "error": "Escribe un mensaje válido."})
            return
        texto = content["mensaje"].strip()
        if not texto:
            return
        tipo = content.get("tipo", "consulta")
        if tipo not in ("consulta", "mensaje_equipo"):
            await self.send_json({"evento": "error", "stream_id": stream_id, "error": "Tipo de mensaje no válido."})
            return
        canal = str(content.get("canal") or "grupal").strip().lower()
        if canal not in ("grupal", "privado"):
            await self.send_json({"evento": "error", "stream_id": stream_id, "error": "Canal de chat no válido."})
            return
        if self._tarea and not self._tarea.done():
            await self.send_json({"evento": "error", "stream_id": stream_id, "error": "Ya hay una consulta en curso."})
            return
        self._cancelada = Event()
        self._stream_id = stream_id
        self._tarea = asyncio.create_task(self._ejecutar(texto, stream_id, self._cancelada, tipo, canal))

    async def _ejecutar(self, texto: str, stream_id: str, cancelada: Event, tipo: str, canal: str = "grupal") -> None:
        loop = asyncio.get_running_loop()

        def emitir(evento: dict) -> None:
            # El proveedor HTTP se ejecuta en un hilo y solo el loop ASGI envía al socket.
            if cancelada.is_set() or loop.is_closed():
                raise ConsultaIACancelada("Consulta cancelada.")
            envio = self._enviar_progreso(evento, stream_id)
            try:
                futuro = asyncio.run_coroutine_threadsafe(envio, loop)
            except RuntimeError as exc:
                envio.close()
                cancelada.set()
                raise ConsultaIACancelada("Conexión de la consulta interrumpida.") from exc
            try:
                permitido = futuro.result(timeout=10)
            except Exception as exc:
                futuro.cancel()
                cancelada.set()
                raise ConsultaIACancelada("Conexión de la consulta interrumpida.") from exc
            if not permitido or cancelada.is_set():
                raise ConsultaIACancelada("Consulta cancelada.")

        try:
            res = await database_sync_to_async(services.procesar_mensaje_chat, thread_sensitive=False)(
                self.usuario, self.diagrama_id, texto, emitir=emitir, tipo=tipo, canal=canal,
            )
            payload_final = {**res, "evento": "final", "stream_id": stream_id, "canal": res.get("canal", canal)}
            if payload_final["canal"] == "privado":
                # El chat personal con IA nunca se difunde a otros integrantes.
                if not self._cerrada and await self._verificar_acceso():
                    await self.send_json(payload_final)
            else:
                # Solo el resultado completo y persistido del canal grupal se comparte con el equipo.
                await self.channel_layer.group_send(
                    self.grupo, {"type": "ia.respuesta", "payload": payload_final}
                )
        except ConsultaIACancelada:
            if not self._cerrada and await self._verificar_acceso():
                await self.send_json({"evento": "cancelado", "stream_id": stream_id})
        except ErrorAsistenteIA as exc:
            if not self._cerrada and await self._verificar_acceso():
                await self.send_json({"evento": "error", "stream_id": stream_id, "error": str(exc)})
        except asyncio.CancelledError:
            cancelada.set()
            raise
        except Exception:
            logger.warning("La consulta IA incremental no pudo completarse.")
            if not self._cerrada and await self._verificar_acceso():
                await self.send_json({"evento": "error", "stream_id": stream_id, "error": "No se pudo completar la consulta."})
        finally:
            if self._stream_id == stream_id:
                self._stream_id = None
                self._cancelada = None

    async def _enviar_progreso(self, evento: dict, stream_id: str) -> bool:
        if self._cerrada or not await self._verificar_acceso():
            return False
        await self.send_json({**evento, "stream_id": stream_id})
        return True

    async def ia_respuesta(self, event: dict) -> None:
        if await self._verificar_acceso():
            await self.send_json(event["payload"])

    async def _verificar_acceso(self) -> bool:
        autorizado = await database_sync_to_async(colaboracion_api.puede_ver)(self.usuario.id, self.diagrama_id)
        if not autorizado:
            self._cerrada = True
            if self._cancelada:
                self._cancelada.set()
            await self.channel_layer.group_discard(self.grupo, self.channel_name)
            await self.close(code=4403)
        return autorizado
