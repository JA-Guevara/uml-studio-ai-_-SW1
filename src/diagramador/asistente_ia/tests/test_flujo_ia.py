"""El chat propone, la confirmación cambia el modelo y la repetición no duplica."""
from threading import Event
from unittest.mock import patch

import pytest
from asgiref.sync import async_to_sync
from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.urls import reverse

from diagramador.asistente_ia.domain.contratos import AccionPlanificada, ResultadoIA
from diagramador.asistente_ia.infrastructure.models import MensajeAsistente, SolicitudAccionIA
from diagramador.asistente_ia.infrastructure.proveedores.reglas import ProveedorReglas
from diagramador.asistente_ia.routing import websocket_urlpatterns
from diagramador.diagramas import api as diagramas_api

pytestmark = pytest.mark.django_db


@pytest.fixture
def espacio(client):
    usuario = get_user_model().objects.create_user(correo="ia@example.test", nombre="Ana", password="Prueba-2026-test")
    diagrama = diagramas_api.crear_diagrama_desde_modelo(usuario.id, "Prueba IA", {
        "clases": [{"id": "c1", "nombre": "Cliente"}], "relaciones": [], "notas": [],
    })
    client.force_login(usuario)
    return usuario, diagrama["id"]


def test_crear_atributo_confirmar_y_repetir(client, espacio):
    _, diagrama_id = espacio
    url = reverse("asistente_ia:conversar", args=[diagrama_id])
    confirmar = reverse("asistente_ia:confirmar", args=[diagrama_id])
    with patch("diagramador.asistente_ia.contenedor.obtener_proveedor_ia", return_value=ProveedorReglas()):
        respuesta = client.post(url, {"mensaje": "Agrega atributo direccion de tipo String a Cliente"}, content_type="application/json")
    assert respuesta.status_code == 200, respuesta.content
    solicitud_id = respuesta.json()["solicitud_id"]
    assert solicitud_id
    assert not diagramas_api.obtener_modelo(diagrama_id)["clases"][0]["atributos"]
    datos = {"solicitud_id": solicitud_id, "decision": "confirmar"}
    aplicada = client.post(confirmar, datos, content_type="application/json")
    assert aplicada.status_code == 200, aplicada.content
    assert aplicada.json()["estado"] == "aplicada"
    revision = aplicada.json()["revision"]
    assert client.post(confirmar, datos, content_type="application/json").status_code == 400
    assert diagramas_api.obtener_diagrama_resumen(diagrama_id)["revision"] == revision
    atributos = diagramas_api.obtener_modelo(diagrama_id)["clases"][0]["atributos"]
    assert [(a["nombre"], a["tipo"]) for a in atributos] == [("direccion", "String")]


def test_rechazo_no_modifica(client, espacio):
    _, diagrama_id = espacio
    with patch("diagramador.asistente_ia.contenedor.obtener_proveedor_ia", return_value=ProveedorReglas()):
        res = client.post(reverse("asistente_ia:conversar", args=[diagrama_id]),
                          {"mensaje": "Crea clase Pedido"}, content_type="application/json").json()
    assert res["solicitud_id"]
    respuesta = client.post(reverse("asistente_ia:confirmar", args=[diagrama_id]),
                            {"solicitud_id": res["solicitud_id"], "decision": "rechazar"}, content_type="application/json")
    assert respuesta.status_code == 200
    assert len(diagramas_api.obtener_modelo(diagrama_id)["clases"]) == 1


def test_propuesta_invalida_no_crea_solicitud(client, espacio):
    _, diagrama_id = espacio

    class MotorInvalido:
        def generar_respuesta(self, contexto):
            return ResultadoIA(modo="ops", respuesta="Dos operaciones", acciones=[
                AccionPlanificada(tipo="agregar_nota", datos={"texto": "válida"}),
                AccionPlanificada(tipo="agregar_atributo", datos={"nombre": "dato", "clase": "NoExiste", "tipo": "String"}),
            ])

    with patch("diagramador.asistente_ia.contenedor.obtener_proveedor_ia", return_value=MotorInvalido()):
        res = client.post(reverse("asistente_ia:conversar", args=[diagrama_id]),
                          {"mensaje": "Acciones"}, content_type="application/json").json()
    assert res["modo"] == "question" and not res["solicitud_id"]
    assert not SolicitudAccionIA.objects.filter(diagrama_id=diagrama_id).exists()
    assert not diagramas_api.obtener_modelo(diagrama_id)["notas"]


def test_propuesta_rechazada_no_pide_pulsar_confirmar(client, espacio):
    _, diagrama_id = espacio
    with patch("diagramador.asistente_ia.contenedor.obtener_proveedor_ia", return_value=ProveedorReglas()):
        res = client.post(
            reverse("asistente_ia:conversar", args=[diagrama_id]),
            {"mensaje": "Crea clase Cliente"},
            content_type="application/json",
        ).json()
    assert res["modo"] == "question" and not res["solicitud_id"]
    assert "confirmar" not in res["respuesta"].lower()
    assert "propongo" not in res["respuesta"].lower()
    assert "ya existe" in res["respuesta"].lower()


def test_externo_no_puede_leer_ni_conversar(client, espacio):
    _, diagrama_id = espacio
    externo = get_user_model().objects.create_user(correo="externo@example.test", nombre="Externo", password="Prueba-2026-test")
    client.force_login(externo)
    url = reverse("asistente_ia:conversar", args=[diagrama_id])
    assert client.get(url).status_code == 403
    assert client.post(url, {"mensaje": "Hola"}, content_type="application/json").status_code == 403


def test_uuid_invalido_no_da_error_500(client, espacio):
    _, did = espacio
    res = client.post(reverse("asistente_ia:confirmar", args=[did]),
                      {"solicitud_id": "no-es-uuid", "decision": "confirmar"}, content_type="application/json")
    assert res.status_code == 400


def test_chat_equipo_no_invoca_ia_y_mencion_si(client, espacio):
    _, did = espacio
    url = reverse("asistente_ia:conversar", args=[did])
    with patch("diagramador.asistente_ia.contenedor.obtener_proveedor_ia") as proveedor:
        res = client.post(url, {"tipo": "mensaje_equipo", "mensaje": "Revisemos Cliente mañana"}, content_type="application/json")
        assert res.status_code == 200 and res.json()["modo"] == "equipo"
        proveedor.assert_not_called()
        assert MensajeAsistente.objects.filter(diagrama_id=did).count() == 1
        assert not SolicitudAccionIA.objects.filter(diagrama_id=did).exists()
        proveedor.return_value = ProveedorReglas()
        res = client.post(url, {"tipo": "mensaje_equipo", "mensaje": "@IA agrega atributo direccion String a Cliente"}, content_type="application/json")
        assert res.status_code == 200 and res.json()["solicitud_id"]
        proveedor.assert_called_once()
    assert MensajeAsistente.objects.filter(diagrama_id=did).count() == 3


def test_saludo_mencionado_es_breve_y_no_requiere_proveedor(client, espacio):
    _, did = espacio
    url = reverse("asistente_ia:conversar", args=[did])
    with patch("diagramador.asistente_ia.contenedor.obtener_proveedor_ia") as proveedor:
        res = client.post(url, {"tipo": "consulta", "mensaje": "@IA Hola"}, content_type="application/json")
        assert res.status_code == 200
        assert res.json()["respuesta"].startswith("¡Hola!") and not res.json()["acciones"]
        proveedor.assert_not_called()


@pytest.mark.django_db(transaction=True)
def test_websocket_mensaje_equipo_se_difunde_sin_ia(espacio):
    usuario, did = espacio

    async def escenario():
        emisor = WebsocketCommunicator(URLRouter(websocket_urlpatterns), f"/ws/asistente-ia/{did}/")
        receptor = WebsocketCommunicator(URLRouter(websocket_urlpatterns), f"/ws/asistente-ia/{did}/")
        emisor.scope["user"] = receptor.scope["user"] = usuario
        assert (await emisor.connect())[0]
        assert (await receptor.connect())[0]
        try:
            await emisor.send_json_to({"tipo": "mensaje_equipo", "mensaje": "Hola equipo", "stream_id": "equipo-1"})
            primero = await emisor.receive_json_from(timeout=3)
            segundo = await receptor.receive_json_from(timeout=3)
            assert primero == segundo
            assert primero["evento"] == "final" and primero["modo"] == "equipo"
        finally:
            await emisor.disconnect()
            await receptor.disconnect()

    with patch("diagramador.asistente_ia.contenedor.obtener_proveedor_ia") as proveedor:
        async_to_sync(escenario)()
        proveedor.assert_not_called()
    assert MensajeAsistente.objects.filter(diagrama_id=did).count() == 1


@pytest.mark.django_db(transaction=True)
def test_websocket_stream_provisional_cancelado_no_persiste(espacio):
    usuario, did = espacio
    continuar = Event()

    class Motor:
        def generar_respuesta_stream(self, contexto, emitir):
            emitir({"evento": "fragmento", "texto": "Borrador", "fragmentos": 1})
            continuar.wait(timeout=5)
            emitir({"evento": "fragmento", "texto": "No debe persistirse", "fragmentos": 2})
            return ResultadoIA(respuesta="No debe persistirse")

    async def escenario():
        ws = WebsocketCommunicator(URLRouter(websocket_urlpatterns), f"/ws/asistente-ia/{did}/")
        ws.scope["user"] = usuario
        conectado, _ = await ws.connect()
        assert conectado
        try:
            await ws.send_json_to({"mensaje": "Pregunta", "stream_id": "prueba-stream"})
            primero = await ws.receive_json_from(timeout=3)
            assert primero["evento"] == "preparando"
            borrador = await ws.receive_json_from(timeout=3)
            assert borrador["evento"] == "fragmento" and borrador["texto"] == "Borrador"
            await ws.send_json_to({"tipo": "cancelar", "stream_id": "prueba-stream"})
            cancelando = await ws.receive_json_from(timeout=3)
            assert cancelando["evento"] == "cancelando"
            continuar.set()
            cancelado = await ws.receive_json_from(timeout=3)
            assert cancelado["evento"] == "cancelado"
        finally:
            continuar.set()
            await ws.disconnect()

    with patch("diagramador.asistente_ia.contenedor.obtener_proveedor_ia", return_value=Motor()):
        async_to_sync(escenario)()
    assert not MensajeAsistente.objects.filter(diagrama_id=did).exists()
    assert not SolicitudAccionIA.objects.filter(diagrama_id=did).exists()


def _agregar_colaborador_via_flujo(client, propietario, companero, diagrama_id, rol="editor"):
    """Agrega un colaborador usando solo colaboracion.api y rutas públicas (respeta Regla 4)."""
    from diagramador.colaboracion import api as colaboracion_api

    enviadas, _ = colaboracion_api.enviar_invitaciones_iniciales(
        propietario, diagrama_id, [{"correo": companero.correo, "rol": rol}],
    )
    assert enviadas == 1
    client.force_login(companero)
    r_resumen = client.get(reverse("colaboracion:resumen_notificaciones"))
    assert r_resumen.status_code == 200
    invitaciones = r_resumen.json()["invitaciones"]
    assert invitaciones
    r_acep = client.post(reverse("colaboracion:aceptar_invitacion", args=[invitaciones[0]["id"]]))
    assert r_acep.status_code in (200, 302)
    client.force_login(propietario)


def test_chat_privado_aislado_por_usuario_y_sin_mencion_ia(client, espacio):
    propietario, did = espacio
    companero = get_user_model().objects.create_user(
        correo="editor_chat@example.test", nombre="Carlos", password="Prueba-2026-test",
    )
    _agregar_colaborador_via_flujo(client, propietario, companero, did, rol="editor")
    url = reverse("asistente_ia:conversar", args=[did])
    confirmar = reverse("asistente_ia:confirmar", args=[did])

    with patch("diagramador.asistente_ia.contenedor.obtener_proveedor_ia", return_value=ProveedorReglas()):
        res = client.post(
            url,
            {"tipo": "mensaje_equipo", "canal": "privado", "mensaje": "Crea clase Factura"},
            content_type="application/json",
        )
    assert res.status_code == 200
    datos = res.json()
    assert datos["canal"] == "privado" and datos["solicitud_id"]

    # El propietario ve su mensaje en privado, pero no en grupal; además recibe participantes para @menciones.
    priv_prop = client.get(f"{url}?canal=privado").json()
    grup_prop = client.get(f"{url}?canal=grupal").json()
    assert len(priv_prop["mensajes"]) == 2
    assert len(grup_prop["mensajes"]) == 0
    assert any(p["etiqueta"] == "IA" and p["es_ia"] for p in grup_prop["participantes"])
    assert any(p["nombre"] == "Carlos" for p in grup_prop["participantes"])

    # Otro editor en el mismo diagrama NO ve el chat privado ni puede confirmar esa propuesta privada.
    client.force_login(companero)
    priv_comp = client.get(f"{url}?canal=privado").json()
    assert priv_comp["mensajes"] == []
    intento = client.post(
        confirmar,
        {"solicitud_id": datos["solicitud_id"], "decision": "confirmar"},
        content_type="application/json",
    )
    assert intento.status_code == 403

    # El propietario sí puede confirmarla.
    client.force_login(propietario)
    ok = client.post(
        confirmar,
        {"solicitud_id": datos["solicitud_id"], "decision": "confirmar"},
        content_type="application/json",
    )
    assert ok.status_code == 200 and ok.json()["estado"] == "aplicada"


@pytest.mark.django_db(transaction=True)
def test_websocket_chat_privado_no_se_difunde_a_otro_integrante(client, espacio):
    propietario, did = espacio
    companero = get_user_model().objects.create_user(
        correo="editor_ws@example.test", nombre="Lucia", password="Prueba-2026-test",
    )
    _agregar_colaborador_via_flujo(client, propietario, companero, did, rol="editor")

    async def escenario():
        ws_prop = WebsocketCommunicator(URLRouter(websocket_urlpatterns), f"/ws/asistente-ia/{did}/")
        ws_comp = WebsocketCommunicator(URLRouter(websocket_urlpatterns), f"/ws/asistente-ia/{did}/")
        ws_prop.scope["user"] = propietario
        ws_comp.scope["user"] = companero
        assert (await ws_prop.connect())[0]
        assert (await ws_comp.connect())[0]
        try:
            await ws_prop.send_json_to({
                "tipo": "consulta", "canal": "privado", "mensaje": "Hola", "stream_id": "priv-1",
            })
            eventos = []
            for _ in range(5):
                msg = await ws_prop.receive_json_from(timeout=3)
                eventos.append(msg)
                if msg.get("evento") == "final":
                    break
            assert eventos[-1]["evento"] == "final" and eventos[-1]["canal"] == "privado"
            assert await ws_comp.receive_nothing(timeout=0.3)
        finally:
            await ws_prop.disconnect()
            await ws_comp.disconnect()

    async_to_sync(escenario)()


def test_imagen_sobre_lienzo_existente_conserva_acciones_validas(client, espacio):
    from django.core.files.uploadedfile import SimpleUploadedFile

    _, did = espacio

    class ExtractorMixto:
        def extraer_desde_imagen(self, imagen_bytes, mime, modelo_actual):
            return ResultadoIA(
                modo="ops",
                respuesta="Detectadas Cliente y Pedido.",
                motor="gemini-vision:test",
                acciones=[
                    AccionPlanificada(tipo="crear_clase", datos={"nombre": "Cliente"}),  # ya existe
                    AccionPlanificada(tipo="crear_clase", datos={"nombre": "Pedido"}),
                    AccionPlanificada(
                        tipo="crear_relacion",
                        datos={"origen": "Cliente", "destino": "Pedido", "tipo_relacion": "composicion"},
                    ),
                ],
            )

    foto = SimpleUploadedFile("pizarra.jpg", b"\xff\xd8\xff\xe0fakejpg", content_type="image/jpeg")
    with patch("diagramador.asistente_ia.contenedor.obtener_extractor_vision", return_value=ExtractorMixto()):
        res = client.post(reverse("asistente_ia:imagen", args=[did]), {"imagen": foto, "canal": "privado"})
    assert res.status_code == 200, res.content
    datos = res.json()
    assert datos["ok"] is True and datos["total_acciones"] == 2 and datos["solicitud_id"]
