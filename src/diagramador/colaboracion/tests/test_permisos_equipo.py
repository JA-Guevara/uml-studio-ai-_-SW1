"""Invitación, modificación del rol, revocación y retirada reales sobre SQLite."""
import pytest
from asgiref.sync import async_to_sync
from channels.db import database_sync_to_async
from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.core import mail
from django.urls import reverse

from diagramador.colaboracion import api as colab_api
from diagramador.colaboracion.domain.errores import InvitacionInvalida, PermisoColaboracionDenegado
from diagramador.colaboracion.features.gestionar_colaboradores import services as gestion
from diagramador.colaboracion.features.responder_invitaciones import services as respuesta
from diagramador.colaboracion.routing import websocket_urlpatterns
from diagramador.diagramas import api as diagramas_api

pytestmark = pytest.mark.django_db


@pytest.fixture
def equipo():
    modelo = get_user_model()
    propietario = modelo.objects.create_user(correo="prop@example.test", nombre="Propietario", password="Prueba-2026-test")
    invitado = modelo.objects.create_user(correo="editor@example.test", nombre="Invitado", password="Prueba-2026-test")
    externo = modelo.objects.create_user(correo="fuera@example.test", nombre="Externo", password="Prueba-2026-test")
    diagrama = diagramas_api.crear_diagrama_desde_modelo(propietario.id, "Equipo prueba", {})
    return propietario, invitado, externo, diagrama["id"]


def test_cambio_de_rol_y_retiro(equipo):
    propietario, invitado, externo, did = equipo
    invitacion = gestion.invitar_por_correo(propietario, did, correo=invitado.correo, rol="editor")
    with pytest.raises(InvitacionInvalida):
        respuesta.aceptar_invitacion(externo, invitacion.id)
    respuesta.aceptar_invitacion(invitado, invitacion.id)
    assert colab_api.puede_editar(invitado.id, did)
    miembro = gestion.obtener_panel_colaboradores(propietario, did)["miembros"][0]
    with pytest.raises(PermisoColaboracionDenegado):
        gestion.cambiar_rol_colaborador(invitado, did, miembro["id"], "lector")
    gestion.cambiar_rol_colaborador(propietario, did, miembro["id"], "lector")
    assert colab_api.puede_ver(invitado.id, did) and not colab_api.puede_editar(invitado.id, did)
    gestion.retirar_colaborador(propietario, did, miembro["id"])
    assert not colab_api.puede_ver(invitado.id, did)


def test_revocar_invitacion_impide_aceptar(equipo):
    propietario, invitado, _, did = equipo
    invitacion = gestion.invitar_por_correo(propietario, did, correo=invitado.correo, rol="lector")
    gestion.revocar_invitacion(propietario, did, invitacion.id)
    with pytest.raises(InvitacionInvalida):
        respuesta.aceptar_invitacion(invitado, invitacion.id)
    assert not colab_api.puede_ver(invitado.id, did)


def test_pantallas_renderizan_propietario_remitente_e_invitacion(client, equipo):
    propietario, invitado, _, did = equipo
    inv = gestion.invitar_por_correo(propietario, did, correo=invitado.correo, rol="editor")
    client.force_login(propietario)
    panel = client.get(reverse("colaboracion:colaboradores", args=[did]))
    assert panel.status_code == 200
    assert propietario.correo in panel.content.decode()
    client.force_login(invitado)
    bandeja = client.get(reverse("colaboracion:mis_invitaciones"))
    assert bandeja.status_code == 200
    assert propietario.nombre in bandeja.content.decode()
    assert str(inv.id) in bandeja.content.decode()
    assert respuesta.listar_bandeja(invitado)["invitaciones"][0]["remitente"]["nombre"] == propietario.nombre


@pytest.mark.django_db(transaction=True)
def test_socket_abierto_respeta_nuevo_rol_y_retiro(equipo):
    propietario, invitado, _, did = equipo
    invitacion = gestion.invitar_por_correo(propietario, did, correo=invitado.correo, rol="editor")
    respuesta.aceptar_invitacion(invitado, invitacion.id)
    miembro = gestion.obtener_panel_colaboradores(propietario, did)["miembros"][0]

    async def escenario():
        ws = WebsocketCommunicator(URLRouter(websocket_urlpatterns), f"/ws/colaboracion/{did}/")
        ws.scope["user"] = invitado
        conectado, _ = await ws.connect()
        assert conectado
        try:
            assert (await ws.receive_json_from())["tipo"] == "PRESENCIA"
            await database_sync_to_async(gestion.cambiar_rol_colaborador)(propietario, did, miembro["id"], "lector")
            await ws.send_json_to({"tipo": "LOCK_ELEMENT", "elemento_id": "clase-1"})
            # El servidor consulta el rol actual, no el rol con que abrió la conexión.
            for _ in range(5):
                evento = await ws.receive_json_from(timeout=2)
                if evento["tipo"] == "BLOQUEO_RECHAZADO":
                    break
            else:
                pytest.fail("El lector pudo solicitar un bloqueo")
            await database_sync_to_async(gestion.retirar_colaborador)(propietario, did, miembro["id"])
            await ws.send_json_to({"tipo": "CURSOR", "x": 1, "y": 2})
            salida = await ws.receive_output(timeout=2)
            assert salida["type"] == "websocket.close" and salida["code"] == 4403
        finally:
            await ws.disconnect()

    async_to_sync(escenario)()


@pytest.mark.django_db(transaction=True)
def test_colaboracion_concurrente_tres_usuarios_presencia_bloqueo_y_edicion(client):
    """Tres usuarios simultáneos (propietario, editor, lector): presencia, bloqueo 423 y difusión en vivo."""
    modelo_usr = get_user_model()
    propietario = modelo_usr.objects.create_user(correo="prop3@example.test", nombre="Ana Prop", password="Prueba-2026-test")
    editor = modelo_usr.objects.create_user(correo="ed3@example.test", nombre="Carlos Ed", password="Prueba-2026-test")
    lector = modelo_usr.objects.create_user(correo="lec3@example.test", nombre="Sofia Lec", password="Prueba-2026-test")
    diagrama = diagramas_api.crear_diagrama_desde_modelo(
        propietario.id,
        "Proyecto Equipo 3",
        {"clases": [{"id": "c1", "nombre": "Cliente", "x": 100, "y": 100}], "relaciones": [], "notas": []},
    )
    did = diagrama["id"]
    for usuario, rol in ((editor, "editor"), (lector, "lector")):
        inv = gestion.invitar_por_correo(propietario, did, correo=usuario.correo, rol=rol)
        respuesta.aceptar_invitacion(usuario, inv.id)

    async def esperar_tipo(ws, tipo_esperado):
        for _ in range(10):
            ev = await ws.receive_json_from(timeout=3)
            if ev.get("tipo") == tipo_esperado:
                return ev
        pytest.fail(f"No llegó evento {tipo_esperado}")

    async def escenario():
        ws_prop = WebsocketCommunicator(URLRouter(websocket_urlpatterns), f"/ws/colaboracion/{did}/")
        ws_ed = WebsocketCommunicator(URLRouter(websocket_urlpatterns), f"/ws/colaboracion/{did}/")
        ws_lec = WebsocketCommunicator(URLRouter(websocket_urlpatterns), f"/ws/colaboracion/{did}/")
        ws_prop.scope["user"] = propietario
        ws_ed.scope["user"] = editor
        ws_lec.scope["user"] = lector
        assert (await ws_prop.connect())[0]
        assert (await ws_ed.connect())[0]
        assert (await ws_lec.connect())[0]
        try:
            presencia_lec = await esperar_tipo(ws_lec, "PRESENCIA")
            nombres = {c["nombre"] for c in presencia_lec["conectados"]}
            assert {"Ana Prop", "Carlos Ed", "Sofia Lec"}.issubset(nombres)

            # Propietario bloquea c1 -> todos reciben ELEMENTO_BLOQUEADO con su color único.
            await ws_prop.send_json_to({"tipo": "LOCK_ELEMENT", "elemento_id": "c1"})
            ev_ed = await esperar_tipo(ws_ed, "ELEMENTO_BLOQUEADO")
            ev_lec = await esperar_tipo(ws_lec, "ELEMENTO_BLOQUEADO")
            assert ev_ed["elemento_id"] == "c1" and ev_lec["elemento_id"] == "c1"
            assert ev_ed["bloqueado_por"].get("color", "").startswith("#")
            assert ev_ed["bloqueado_por"]["color"] == ev_lec["bloqueado_por"]["color"]

            # Editor mueve el mouse -> Propietario y Lector reciben su cursor con su color propio.
            await ws_ed.send_json_to({"tipo": "CURSOR", "x": 310, "y": 195})
            cur_prop = await esperar_tipo(ws_prop, "CURSOR")
            cur_lec = await esperar_tipo(ws_lec, "CURSOR")
            assert cur_prop["nombre"] == "Carlos Ed" and cur_prop["color"].startswith("#")
            assert (cur_prop["x"], cur_prop["y"]) == (310.0, 195.0)
            assert cur_lec["color"] == cur_prop["color"] and cur_lec["rol"] == "editor"

            # Editor y Lector no pueden tomar el bloqueo mientras lo tiene Propietario.
            await ws_ed.send_json_to({"tipo": "LOCK_ELEMENT", "elemento_id": "c1"})
            assert (await esperar_tipo(ws_ed, "BLOQUEO_RECHAZADO"))["elemento_id"] == "c1"
            await ws_lec.send_json_to({"tipo": "LOCK_ELEMENT", "elemento_id": "c1"})
            assert (await esperar_tipo(ws_lec, "BLOQUEO_RECHAZADO"))["elemento_id"] == "c1"

            # HTTP PATCH mientras c1 está bloqueada -> 423 para editor y 403 para lector.
            url_op = reverse("diagramas:api_modelo", args=[did])

            def intentar_patch(usr, x_val):
                client.force_login(usr)
                return client.patch(
                    url_op,
                    {"revision_esperada": 1, "operacion": "mover_clase", "elemento_id": "c1", "x": x_val, "y": 140},
                    content_type="application/json",
                )

            r_bloqueado = await database_sync_to_async(intentar_patch)(editor, 220)
            assert r_bloqueado.status_code == 423
            r_lector = await database_sync_to_async(intentar_patch)(lector, 240)
            assert r_lector.status_code == 403

            # Propietario libera c1 -> editor edita con éxito y se difunde a los demás.
            await ws_prop.send_json_to({"tipo": "UNLOCK_ELEMENT", "elemento_id": "c1"})
            assert (await esperar_tipo(ws_ed, "ELEMENTO_DESBLOQUEADO"))["elemento_id"] == "c1"

            r_ok = await database_sync_to_async(intentar_patch)(editor, 260)
            assert r_ok.status_code == 200 and r_ok.json()["revision"] == 2

            ev_sync_prop = await esperar_tipo(ws_prop, "DIAGRAMA_ACTUALIZADO")
            ev_sync_lec = await esperar_tipo(ws_lec, "DIAGRAMA_ACTUALIZADO")
            assert ev_sync_prop["revision"] == 2 and ev_sync_lec["revision"] == 2
        finally:
            await ws_prop.disconnect()
            await ws_ed.disconnect()
            await ws_lec.disconnect()

    async_to_sync(escenario)()


def test_invitacion_envia_correo_enlace_token_y_marca_notificacion_json(client, equipo):
    propietario, invitado, _, did = equipo
    mail.outbox.clear()
    inv = gestion.invitar_por_correo(
        propietario,
        did,
        correo=invitado.correo,
        rol="editor",
        mensaje="Súmate al diseño",
        base_url="http://127.0.0.1:8000",
    )
    assert getattr(inv, "correo_enviado", False) is True
    assert len(mail.outbox) == 1
    assert f"/colaboracion/invitaciones/token/{inv.token}/" in mail.outbox[0].body

    # Acceso sin sesión muestra la tarjeta e invita a iniciar sesión / registrarse
    url_token = reverse("colaboracion:invitacion_token", args=[inv.token])
    res_anon = client.get(url_token)
    assert res_anon.status_code == 200
    assert "Iniciar sesión" in res_anon.content.decode()

    # Acceso autenticado permite aceptar y marca la notificación por AJAX
    client.force_login(invitado)
    res_auth = client.get(url_token)
    assert res_auth.status_code == 200
    assert "Aceptar y abrir diagrama" in res_auth.content.decode()

    resumen = client.get(reverse("colaboracion:resumen_notificaciones")).json()
    assert resumen["total_invitaciones"] == 1 and resumen["no_leidas"] == 1
    notif_url = resumen["notificaciones"][0]["url_leida"]
    r_leida = client.post(notif_url, HTTP_ACCEPT="application/json")
    assert r_leida.status_code == 200 and r_leida.json()["ok"] is True
    assert client.get(reverse("colaboracion:resumen_notificaciones")).json()["no_leidas"] == 0


@pytest.mark.django_db(transaction=True)
def test_ws_notificaciones_entrega_aviso_en_vivo_al_invitado(equipo):
    propietario, invitado, _, did = equipo

    async def escenario():
        # Usuario anónimo rechazado con 4401
        ws_anon = WebsocketCommunicator(URLRouter(websocket_urlpatterns), "/ws/notificaciones/")
        conectado_anon, code_anon = await ws_anon.connect()
        assert not conectado_anon and code_anon == 4401

        ws_inv = WebsocketCommunicator(URLRouter(websocket_urlpatterns), "/ws/notificaciones/")
        ws_inv.scope["user"] = invitado
        assert (await ws_inv.connect())[0]
        try:
            await database_sync_to_async(gestion.invitar_por_correo)(
                propietario, did, correo=invitado.correo, rol="editor"
            )
            aviso = await ws_inv.receive_json_from(timeout=3)
            assert aviso["tipo"] == "NOTIFICACION_NUEVA"
            assert "te invitó" in aviso["titulo"]
            assert "/colaboracion/invitaciones/token/" in aviso["enlace"]
        finally:
            await ws_inv.disconnect()

    async_to_sync(escenario)()
