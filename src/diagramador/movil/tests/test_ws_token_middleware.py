"""Revocación de Bearer en conexiones móviles ya establecidas."""
import asyncio
from types import SimpleNamespace

import pytest

from diagramador.movil.infrastructure import ws_middleware


@pytest.mark.parametrize("ruta", [
    "/ws/notificaciones/",
    "/ws/colaboracion/00000000-0000-0000-0000-000000000001/",
    "/ws/asistente-ia/00000000-0000-0000-0000-000000000001/",
])
@pytest.mark.parametrize("sentido", ["entrada", "salida"])
def test_bearer_revocado_en_todos_los_canales(monkeypatch, ruta, sentido):
    usuario = SimpleNamespace(pk=1, is_authenticated=True)
    anonimo = SimpleNamespace(pk=None, is_authenticated=False)
    mensajes = []
    revocado = False
    recibidos = iter([{"type": "websocket.connect"}, {"type": "websocket.receive", "text": "acción"}])

    async def resolver(_token):
        return anonimo if revocado else usuario

    async def recibir():
        return next(recibidos)

    async def enviar(evento):
        mensajes.append(evento)

    async def consumidor(scope, receive, send):
        nonlocal revocado
        assert scope["user"] is usuario
        assert (await receive())["type"] == "websocket.connect"
        await send({"type": "websocket.accept"})
        revocado = True
        if sentido == "entrada":
            assert await receive() == {"type": "websocket.disconnect", "code": 4401}
        else:
            await send({"type": "websocket.send", "text": "dato reservado"})
        # El middleware no debe enviar más eventos de datos tras el cierre.
        await send({"type": "websocket.send", "text": "otro dato"})

    monkeypatch.setattr(ws_middleware, "_resolver_usuario_por_token", resolver)
    middleware = ws_middleware.TokenOOrigenWebSocketMiddleware(consumidor)
    asyncio.run(middleware(
        {"type": "websocket", "path": ruta, "headers": [(b"authorization", b"Bearer token-prueba")]},
        recibir,
        enviar,
    ))
    assert mensajes == [{"type": "websocket.accept"}, {"type": "websocket.close", "code": 4401}]
