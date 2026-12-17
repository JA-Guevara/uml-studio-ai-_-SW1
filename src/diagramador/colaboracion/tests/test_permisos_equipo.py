"""Invitación, modificación del rol, revocación y retirada reales sobre SQLite."""
import pytest
from asgiref.sync import async_to_sync
from channels.db import database_sync_to_async
from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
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
