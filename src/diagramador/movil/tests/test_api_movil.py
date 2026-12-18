"""Pruebas integrales de la API móvil v1 (/api/movil/v1/) y WebSocket con Bearer Token."""
from __future__ import annotations

from datetime import timedelta

import pytest
from asgiref.sync import async_to_sync
from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from diagramador.asistente_ia.routing import websocket_urlpatterns as asistente_ws
from diagramador.colaboracion import api as colaboracion_api
from diagramador.colaboracion.routing import websocket_urlpatterns as colaboracion_ws
from diagramador.diagramas import api as diagramas_api
from diagramador.movil.infrastructure.models import TokenMovil
from diagramador.movil.infrastructure.ws_middleware import TokenOOrigenWebSocketMiddleware

pytestmark = pytest.mark.django_db


def _bearer(token: str) -> dict[str, str]:
    return {"HTTP_AUTHORIZATION": f"Bearer {token}"}


def _login(client, correo: str, password: str, dispositivo: str = "Pixel QA"):
    return client.post(
        "/api/movil/v1/login",
        {"correo": correo, "password": password, "dispositivo": dispositivo},
        content_type="application/json",
    )


@pytest.fixture
def escenario_movil():
    cache.clear()
    modelo_usr = get_user_model()
    propietario = modelo_usr.objects.create_user(
        correo="prop_movil@example.test", nombre="Ana Propietaria", password="Clave-Segura-2026"
    )
    invitado = modelo_usr.objects.create_user(
        correo="inv_movil@example.test", nombre="Carlos Invitado", password="Clave-Segura-2026"
    )
    externo = modelo_usr.objects.create_user(
        correo="ext_movil@example.test", nombre="Luis Externo", password="Clave-Segura-2026"
    )
    diagrama = diagramas_api.crear_diagrama_desde_modelo(
        propietario.id,
        "Tienda Móvil",
        {
            "clases": [
                {
                    "id": "c1",
                    "nombre": "Cliente",
                    "tipo_elemento": "clase",
                    "atributos": [{"id": "a1", "nombre": "id", "tipo": "UUID", "es_clave_primaria": True}],
                    "metodos": [],
                }
            ],
            "relaciones": [],
            "notas": [],
        },
    )
    return propietario, invitado, externo, diagrama["id"]


def test_login_hash_sha256_logout_vencimiento_y_bloqueo(client, escenario_movil):
    propietario, _, _, _ = escenario_movil

    # Login correcto
    r_ok = _login(client, propietario.correo, "Clave-Segura-2026", "Samsung S24")
    assert r_ok.status_code == 200, r_ok.content
    datos = r_ok.json()
    token = datos["token"]
    assert datos["tipo"] == "Bearer"
    assert datos["usuario"]["correo"] == propietario.correo
    assert datos["actualizado_en"]

    # En BD el token nunca se guarda en texto plano
    fila = TokenMovil.objects.get(usuario=propietario)
    assert fila.token_hash != token and len(fila.token_hash) == 64

    # /me funciona con Bearer y falla sin él
    assert client.get("/api/movil/v1/me").status_code == 401
    r_me = client.get("/api/movil/v1/me", **_bearer(token))
    assert r_me.status_code == 200 and r_me.json()["dispositivo"] == "Samsung S24"

    # Token vencido devuelve 401
    TokenMovil.objects.filter(pk=fila.pk).update(expira_en=timezone.now() - timedelta(minutes=1))
    assert client.get("/api/movil/v1/me", **_bearer(token)).status_code == 401

    # Nuevo token -> logout revoca -> siguiente petición 401
    token2 = _login(client, propietario.correo, "Clave-Segura-2026").json()["token"]
    r_out = client.post("/api/movil/v1/logout", **_bearer(token2))
    assert r_out.status_code == 200 and r_out.json()["ok"] is True
    assert client.get("/api/movil/v1/me", **_bearer(token2)).status_code == 401

    # 5 intentos fallidos -> 429 bloqueo
    for _ in range(5):
        r_bad = _login(client, propietario.correo, "clave-incorrecta")
        assert r_bad.status_code == 401
    r_bloq = _login(client, propietario.correo, "Clave-Segura-2026")
    assert r_bloq.status_code == 429


def test_externo_recibe_403_en_todos_los_endpoints_del_diagrama(client, escenario_movil):
    _, _, externo, did = escenario_movil
    token_ext = _login(client, externo.correo, "Clave-Segura-2026").json()["token"]
    hdr = _bearer(token_ext)

    assert client.get(f"/api/movil/v1/diagramas/{did}", **hdr).status_code == 403
    assert client.get(f"/api/movil/v1/diagramas/{did}/versiones", **hdr).status_code == 403
    assert client.get(f"/api/movil/v1/diagramas/{did}/actividad", **hdr).status_code == 403
    assert client.get(f"/api/movil/v1/diagramas/{did}/chat", **hdr).status_code == 403
    assert client.post(
        f"/api/movil/v1/diagramas/{did}/chat",
        {"mensaje": "Intruso"},
        content_type="application/json",
        **hdr,
    ).status_code == 403
    assert client.post(
        f"/api/movil/v1/diagramas/{did}/chat/confirmar",
        {"solicitud_id": "00000000-0000-0000-0000-000000000000", "decision": "confirmar"},
        content_type="application/json",
        **hdr,
    ).status_code == 403


def test_diagramas_svg_versiones_actividad_y_filtro_desde(client, escenario_movil):
    propietario, _, _, did = escenario_movil
    client.force_login(propietario)
    r_save = client.post(reverse("diagramas:guardar_version", args=[did]), {"nombre": "v1 inicial"})
    assert r_save.status_code in (200, 302)
    client.logout()
    token = _login(client, propietario.correo, "Clave-Segura-2026").json()["token"]
    hdr = _bearer(token)

    r_lista = client.get("/api/movil/v1/diagramas", **hdr)
    assert r_lista.status_code == 200
    datos_lista = r_lista.json()
    assert datos_lista["total"] == 1 and datos_lista["diagramas"][0]["rol"] == "propietario"
    assert datos_lista["actualizado_en"]

    # Filtro ?desde= en el futuro devuelve vacío; fecha inválida devuelve 400
    futuro = (timezone.now() + timedelta(hours=1)).isoformat()
    assert client.get("/api/movil/v1/diagramas", {"desde": futuro}, **hdr).json()["total"] == 0
    assert client.get("/api/movil/v1/diagramas", {"desde": "fecha-mala"}, **hdr).status_code == 400

    # Detalle + SVG + QA
    r_det = client.get(f"/api/movil/v1/diagramas/{did}", **hdr)
    assert r_det.status_code == 200
    det = r_det.json()
    assert "<svg" in det["svg"] and det["puede_editar"] is True and det["puntaje_qa"] > 0

    # Versiones + ?desde=
    r_ver = client.get(f"/api/movil/v1/diagramas/{did}/versiones", **hdr)
    assert r_ver.status_code == 200 and r_ver.json()["total"] == 1
    assert client.get(f"/api/movil/v1/diagramas/{did}/versiones", {"desde": futuro}, **hdr).json()["total"] == 0

    # Actividad / bitácora + ?desde=
    r_act = client.get(f"/api/movil/v1/diagramas/{did}/actividad", **hdr)
    assert r_act.status_code == 200 and r_act.json()["total"] >= 1
    assert client.get(f"/api/movil/v1/diagramas/{did}/actividad", {"desde": futuro}, **hdr).json()["total"] == 0


def test_chat_equipo_con_ia_confirmacion_y_notificaciones_moviles(client, escenario_movil):
    propietario, invitado, _, did = escenario_movil
    token_prop = _login(client, propietario.correo, "Clave-Segura-2026").json()["token"]
    hdr_prop = _bearer(token_prop)

    # 1. Mensaje de equipo sin @IA no invoca proveedor
    r_eq = client.post(
        f"/api/movil/v1/diagramas/{did}/chat",
        {"mensaje": "Hola equipo desde Flutter", "canal": "grupal", "tipo": "mensaje_equipo"},
        content_type="application/json",
        **hdr_prop,
    )
    assert r_eq.status_code == 200 and r_eq.json()["modo"] == "equipo"

    # 2. Mención @IA propone cambio confirmable y /confirmar lo aplica al diagrama
    with override_settings(IA_PROVEEDOR="reglas"):
        r_ia = client.post(
            f"/api/movil/v1/diagramas/{did}/chat",
            {"mensaje": "@IA agrega atributo telefono de tipo String a Cliente", "canal": "grupal"},
            content_type="application/json",
            **hdr_prop,
        )
    assert r_ia.status_code == 200, r_ia.content
    sol_id = r_ia.json()["solicitud_id"]
    assert sol_id and len(r_ia.json()["acciones"]) == 1

    r_conf = client.post(
        f"/api/movil/v1/diagramas/{did}/chat/confirmar",
        {"solicitud_id": sol_id, "decision": "confirmar"},
        content_type="application/json",
        **hdr_prop,
    )
    assert r_conf.status_code == 200 and r_conf.json()["estado"] == "aplicada"
    atributos = diagramas_api.obtener_modelo(did)["clases"][0]["atributos"]
    assert any(a["nombre"] == "telefono" for a in atributos)

    # 3. Lectura del historial de chat y ?desde=
    r_hist = client.get(f"/api/movil/v1/diagramas/{did}/chat", {"canal": "grupal"}, **hdr_prop)
    assert r_hist.status_code == 200 and len(r_hist.json()["mensajes"]) == 3
    futuro = (timezone.now() + timedelta(hours=1)).isoformat()
    assert client.get(f"/api/movil/v1/diagramas/{did}/chat", {"canal": "grupal", "desde": futuro}, **hdr_prop).json()["mensajes"] == []

    # 4. Invitación -> bandeja móvil del invitado -> aceptar -> ya puede leer el diagrama
    enviadas, _ = colaboracion_api.enviar_invitaciones_iniciales(
        propietario, did, [{"correo": invitado.correo, "rol": "editor"}]
    )
    assert enviadas == 1
    token_inv = _login(client, invitado.correo, "Clave-Segura-2026").json()["token"]
    hdr_inv = _bearer(token_inv)

    r_not = client.get("/api/movil/v1/notificaciones", **hdr_inv)
    assert r_not.status_code == 200
    bandeja = r_not.json()
    assert len(bandeja["invitaciones"]) == 1 and len(bandeja["notificaciones"]) >= 1
    inv_id = bandeja["invitaciones"][0]["id"]
    notif_id = bandeja["notificaciones"][0]["id"]

    r_leer = client.post(f"/api/movil/v1/notificaciones/{notif_id}/leer", **hdr_inv)
    assert r_leer.status_code == 200 and r_leer.json()["ok"] is True

    r_acep = client.post(
        f"/api/movil/v1/invitaciones/{inv_id}/responder",
        {"decision": "aceptar"},
        content_type="application/json",
        **hdr_inv,
    )
    assert r_acep.status_code == 200
    assert client.get(f"/api/movil/v1/diagramas/{did}", **hdr_inv).status_code == 200


def test_documentacion_openapi_movil_disponible(client):
    r_schema = client.get("/api/movil/v1/openapi.json")
    assert r_schema.status_code == 200
    rutas = r_schema.json().get("paths", {})
    assert "/api/movil/v1/login" in rutas
    assert "/api/movil/v1/diagramas" in rutas
    assert "/api/movil/v1/notificaciones" in rutas
    assert client.get("/api/movil/v1/docs").status_code == 200


@pytest.mark.django_db(transaction=True)
def test_websocket_con_bearer_token_sin_origin_y_rechazo_invalido(client, escenario_movil):
    propietario, _, externo, did = escenario_movil
    token_prop = _login(client, propietario.correo, "Clave-Segura-2026").json()["token"]
    token_ext = _login(client, externo.correo, "Clave-Segura-2026").json()["token"]
    app_ws = TokenOOrigenWebSocketMiddleware(URLRouter(colaboracion_ws + asistente_ws))

    async def escenario():
        # 1. Propietario con Bearer Token y SIN cabecera Origin (como Flutter) -> conecta y recibe PRESENCIA
        ws_ok = WebsocketCommunicator(
            app_ws,
            f"/ws/colaboracion/{did}/",
            headers=[(b"authorization", f"Bearer {token_prop}".encode())],
        )
        conectado, _ = await ws_ok.connect()
        assert conectado
        try:
            ev = await ws_ok.receive_json_from(timeout=3)
            assert ev["tipo"] == "PRESENCIA"
        finally:
            await ws_ok.disconnect()

        # 2. Token falso -> rechazado con 4403
        ws_falso = WebsocketCommunicator(
            app_ws,
            f"/ws/colaboracion/{did}/",
            headers=[(b"authorization", b"Bearer token-totalmente-invalido")],
        )
        conectado_falso, codigo_falso = await ws_falso.connect()
        assert not conectado_falso and codigo_falso == 4403

        # 3. Externo con token válido -> rechazado con 4403
        ws_ext = WebsocketCommunicator(
            app_ws,
            f"/ws/colaboracion/{did}/",
            headers=[(b"authorization", f"Bearer {token_ext}".encode())],
        )
        conectado_ext, codigo_ext = await ws_ext.connect()
        assert not conectado_ext and codigo_ext == 4403

        # 4. Sin Bearer y con Origin malicioso -> bloqueado por AllowedHostsOriginValidator (web intacta)
        ws_web_malo = WebsocketCommunicator(
            app_ws,
            f"/ws/colaboracion/{did}/",
            headers=[(b"origin", b"https://sitio-malicioso.evil")],
        )
        conectado_web, _ = await ws_web_malo.connect()
        assert not conectado_web

    async_to_sync(escenario)()


def test_integracion_contrato_flutter_y_reintentos(client, escenario_movil):
    propietario, _, externo, did = escenario_movil
    assert client.get("/api/movil/v1/salud").json() == {"ok": True}
    client.force_login(propietario)
    client.post(reverse("diagramas:guardar_version", args=[did]), {"nombre": "original"})
    client.logout()
    hdr = _bearer(_login(client, propietario.correo, "Clave-Segura-2026").json()["token"])
    detalle = client.get(f"/api/movil/v1/diagramas/{did}", **hdr).json()
    assert detalle["diagrama"]["propietario"] == propietario.nombre
    assert detalle["miembros"][0]["nombre"] == propietario.nombre
    assert detalle["modelo"]["clases"][0]["nombre"] == "Cliente"
    versiones = client.get(f"/api/movil/v1/diagramas/{did}/versiones", **hdr).json()["versiones"]
    ruta = f"/api/movil/v1/diagramas/{did}/versiones/{versiones[0]['id']}/comparar"
    assert client.get(ruta, **hdr).json()["diferencia"]["hay_cambios"] is False
    hdr_ext = _bearer(_login(client, externo.correo, "Clave-Segura-2026").json()["token"])
    assert client.get(ruta, **hdr_ext).status_code == 403
    chat = f"/api/movil/v1/diagramas/{did}/chat"
    payload = {"mensaje": "Mensaje persistido", "id_local": "cliente-1"}
    primero = client.post(chat, payload, content_type="application/json", **hdr)
    segundo = client.post(chat, payload, content_type="application/json", **hdr)
    assert primero.status_code == segundo.status_code == 200
    assert primero.json()["mensaje_usuario_id"] == segundo.json()["mensaje_usuario_id"]
    assert len(client.get(chat, **hdr).json()["mensajes"]) == 1
    assert client.post(chat, {**payload, "mensaje": "Otro"}, content_type="application/json", **hdr).status_code == 400


def test_password_movil_verifica_actual_y_revoca_sesiones(client, escenario_movil):
    propietario, _, _, _ = escenario_movil
    hdr = _bearer(_login(client, propietario.correo, "Clave-Segura-2026").json()["token"])
    hdr2 = _bearer(_login(client, propietario.correo, "Clave-Segura-2026", "Otro").json()["token"])
    ruta = "/api/movil/v1/password"
    assert client.post(ruta, {"actual": "incorrecta", "nueva": "Nuev4-Clave-Segura-2026"}, content_type="application/json", **hdr).status_code == 400
    assert client.post(ruta, {"actual": "Clave-Segura-2026", "nueva": "Nuev4-Clave-Segura-2026"}, content_type="application/json", **hdr).status_code == 200
    assert client.get("/api/movil/v1/me", **hdr2).status_code == 401
    assert _login(client, propietario.correo, "Nuev4-Clave-Segura-2026").status_code == 200


@pytest.mark.django_db(transaction=True)
def test_notificaciones_ws_bearer_respeta_usuario_y_revocacion(client, escenario_movil):
    propietario, invitado, externo, did = escenario_movil
    token = _login(client, invitado.correo, "Clave-Segura-2026").json()["token"]
    otro_token = _login(client, externo.correo, "Clave-Segura-2026").json()["token"]
    app_ws = TokenOOrigenWebSocketMiddleware(URLRouter(colaboracion_ws + asistente_ws))

    async def escenario():
        from channels.db import database_sync_to_async

        def invitar():
            colaboracion_api.enviar_invitaciones_iniciales(
                propietario, did, [{"correo": invitado.correo, "rol": "editor"}],
            )

        ws = WebsocketCommunicator(app_ws, "/ws/notificaciones/", headers=[
            (b"authorization", f"Bearer {token}".encode()),
        ])
        otro = WebsocketCommunicator(app_ws, "/ws/notificaciones/", headers=[
            (b"authorization", f"Bearer {otro_token}".encode()),
        ])
        assert (await ws.connect())[0]
        assert (await otro.connect())[0]
        try:
            await database_sync_to_async(invitar)()
            aviso = await ws.receive_json_from(timeout=3)
            assert aviso["tipo"] == "NOTIFICACION_NUEVA"
            assert await otro.receive_nothing(timeout=0.2)

            # Revocar sin desconectar primero: cualquier aviso posterior se rechaza.
            def revocar_y_notificar():
                TokenMovil.objects.filter(usuario=invitado).update(revocado=True)
                segundo = diagramas_api.crear_diagrama_desde_modelo(
                    propietario.id, "Segundo diagrama", {"clases": [], "relaciones": [], "notas": []}
                )
                colaboracion_api.enviar_invitaciones_iniciales(
                    propietario, segundo["id"], [{"correo": invitado.correo, "rol": "editor"}],
                )

            await database_sync_to_async(revocar_y_notificar)()
            evento = await ws.receive_output(timeout=3)
            assert evento == {"type": "websocket.close", "code": 4401}
        finally:
            await ws.disconnect()
            await otro.disconnect()

    async_to_sync(escenario)()
