"""Regresión de los contratos HTTP de edición y versiones."""
import json
from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from diagramador.diagramas.domain.modelo_uml import construir_plantilla, normalizar_modelo_dict
from diagramador.diagramas.domain.reglas import validar_modelo_uml
from diagramador.diagramas.models import Diagrama

pytestmark = pytest.mark.django_db


@pytest.fixture
def diagrama(client):
    usuario = get_user_model().objects.create_user(
        correo="propietario@example.test", nombre="Propietario", password="Prueba-local-2026"
    )
    client.force_login(usuario)
    return Diagrama.objects.create(
        propietario=usuario, titulo="Prueba", lienzo=construir_plantilla("ventas").a_dict()
    )


def test_revision_obligatoria_y_conflicto(client, diagrama):
    url = reverse("diagramas:api_modelo", args=[diagrama.pk])
    datos = {"modelo": diagrama.lienzo}
    assert client.put(url, json.dumps(datos), content_type="application/json").status_code == 400
    datos["revision_esperada"] = diagrama.revision + 1
    res = client.put(url, json.dumps(datos), content_type="application/json")
    assert res.status_code == 409
    assert res.json()["revision_actual"] == diagrama.revision


def test_patch_lote_conserva_elementos_no_modificados(client, diagrama):
    url = reverse("diagramas:api_modelo", args=[diagrama.pk])
    clase = dict(diagrama.lienzo["clases"][0], x=999)
    datos = {
        "operacion": "aplicar_lote",
        "revision_esperada": diagrama.revision,
        "datos": {"cambios": {"clases": {"guardar": [clase], "eliminar": []}}},
    }
    res = client.patch(url, json.dumps(datos), content_type="application/json")
    assert res.status_code == 200, res.content
    diagrama.refresh_from_db()
    assert diagrama.lienzo["clases"][0]["x"] == 999
    assert len(diagrama.lienzo["clases"]) == len(res.json()["modelo"]["clases"])
    assert diagrama.revision == 2


def test_bloqueo_de_extremo_impide_eliminar_relacion(client, diagrama):
    url = reverse("diagramas:api_modelo", args=[diagrama.pk])
    rel = diagrama.lienzo["relaciones"][0]
    datos = {
        "operacion": "aplicar_lote",
        "revision_esperada": diagrama.revision,
        "datos": {"cambios": {"relaciones": {"eliminar": [rel["id"]], "guardar": []}}},
    }
    bloqueo = {rel["origen_id"]: {"usuario_id": "otro", "nombre": "Otro colaborador"}}
    with patch("diagramador.colaboracion.api.listar_bloqueos_diagrama", return_value=bloqueo):
        res = client.patch(url, json.dumps(datos), content_type="application/json")
    assert res.status_code == 423
    diagrama.refresh_from_db()
    assert any(r["id"] == rel["id"] for r in diagrama.lienzo["relaciones"])


def test_comparar_uuid_invalido_no_es_error_500(client, diagrama):
    url = reverse("diagramas:comparar_versiones", args=[diagrama.pk])
    assert client.get(url, {"desde": "no-es-uuid"}).status_code == 404
    assert client.get(url).status_code == 404


def test_relacion_duplicada_rechazada_en_put_y_patch(client, diagrama):
    url = reverse("diagramas:api_modelo", args=[diagrama.pk])
    rel = dict(diagrama.lienzo["relaciones"][0], id="rel-repetida")
    revision = diagrama.revision
    nuevo = {**diagrama.lienzo, "relaciones": [*diagrama.lienzo["relaciones"], rel]}
    assert client.put(url, {"modelo": nuevo, "revision_esperada": revision}, content_type="application/json").status_code == 400
    delta = {"operacion": "aplicar_lote", "revision_esperada": revision,
             "datos": {"cambios": {"relaciones": {"guardar": [rel], "eliminar": []}}}}
    assert client.patch(url, delta, content_type="application/json").status_code == 400
    diagrama.refresh_from_db()
    assert diagrama.revision == revision
    assert not any(r["id"] == rel["id"] for r in diagrama.lienzo["relaciones"])
    qa = validar_modelo_uml(normalizar_modelo_dict(nuevo))
    assert any(h.codigo == "RELACION_DUPLICADA" for h in qa.hallazgos)
    # Las asociaciones semánticamente distintas siguen permitidas.
    rel["rol_destino"] = "otroRol"
    assert client.patch(url, delta, content_type="application/json").status_code == 200


def test_crear_proyecto_desde_foto_xmi_e_ia(client, diagrama):
    from django.core.files.uploadedfile import SimpleUploadedFile

    url_crear = reverse("diagramas:crear")

    # 1. Crear nuevo proyecto desde foto/cámara
    fake_vision = {
        "motor": "gemini-vision:demo",
        "respuesta": "Detectadas 2 clases.",
        "operaciones": [
            {"tipo": "crear_clase", "datos": {"nombre": "Libro", "atributos": [{"nombre": "titulo", "tipo": "String"}]}},
            {"tipo": "crear_clase", "datos": {"nombre": "Autor", "atributos": [{"nombre": "nombre", "tipo": "String"}]}},
        ],
        "advertencias": [],
    }
    foto = SimpleUploadedFile("pizarra.png", b"\x89PNG\r\n\x1a\nfake", content_type="image/png")
    with patch("diagramador.asistente_ia.api.extraer_operaciones_desde_imagen", return_value=fake_vision):
        res_img = client.post(url_crear, {"origen": "imagen", "titulo": "Biblioteca Foto", "imagen": foto})
    assert res_img.status_code == 302
    creado_img = Diagrama.objects.get(titulo="Biblioteca Foto")
    assert {c["nombre"] for c in creado_img.lienzo["clases"]} == {"Libro", "Autor"}

    # 2. Crear nuevo proyecto desde archivo XMI (usando el endpoint público, respetando ADR-017)
    xmi_bytes = client.get(reverse("intercambio_xmi:exportar", args=[diagrama.id])).content
    archivo_xmi = SimpleUploadedFile("ventas.xmi", xmi_bytes, content_type="application/xml")
    res_xmi = client.post(url_crear, {"origen": "xmi", "titulo": "Paquete Ventas", "archivo_xmi": archivo_xmi})
    assert res_xmi.status_code == 302
    creado_xmi = Diagrama.objects.get(titulo="Paquete Ventas")
    assert len(creado_xmi.lienzo["clases"]) == len(diagrama.lienzo["clases"])

    # 3. Resumen de campanita de notificaciones
    res_campana = client.get(reverse("colaboracion:resumen_notificaciones"))
    assert res_campana.status_code == 200
    datos_campana = res_campana.json()
    assert {"total", "invitaciones", "notificaciones", "no_leidas"} <= set(datos_campana.keys())

    # 4. Crear proyecto configurando equipo (roles) + QR desde el asistente de creación
    res_equipo = client.post(url_crear, {
        "origen": "plantilla",
        "titulo": "Proyecto con Equipo",
        "plantilla": "ventas",
        "invitados_json": json.dumps([
            {"correo": "ana.editor@uagrm.edu.bo", "rol": "editor"},
            {"correo": "luis.lector@uagrm.edu.bo", "rol": "lector"},
        ]),
        "generar_qr_inicial": "1",
        "tipo_enlace_inicial": "unirse_colaboracion",
        "rol_enlace_inicial": "editor",
        "dias_enlace_inicial": "7",
        "ir_a_acceso": "1",
    })
    assert res_equipo.status_code == 302
    assert "/equipo/?tab=qr" in res_equipo.url
    creado_eq = Diagrama.objects.get(titulo="Proyecto con Equipo")
    res_panel = client.get(reverse("colaboracion:colaboradores", args=[creado_eq.id]))
    assert res_panel.status_code == 200
    html_panel = res_panel.content.decode()
    assert "ana.editor@uagrm.edu.bo" in html_panel
    assert "luis.lector@uagrm.edu.bo" in html_panel
    assert "Matriz de permisos" in html_panel
    assert "Enlace inicial del proyecto" in html_panel


def test_layout_jerarquico_sin_solapes_para_diagrama_extraido():
    from diagramador.diagramas.domain.reglas import organizar_posiciones_modelo

    m = normalizar_modelo_dict({
        "clases": [
            {"id": "c_casa", "nombre": "Casa"},
            {"id": "c_puerta", "nombre": "Puerta"},
            {"id": "c_ventana", "nombre": "Ventana"},
            {"id": "c_calefactor", "nombre": "Calefactor"},
            {"id": "c_persiana", "nombre": "Persiana"},
        ],
        "relaciones": [
            {"id": "r1", "origen_id": "c_casa", "destino_id": "c_puerta", "tipo": "composicion"},
            {"id": "r2", "origen_id": "c_casa", "destino_id": "c_ventana", "tipo": "composicion"},
            {"id": "r3", "origen_id": "c_casa", "destino_id": "c_calefactor", "tipo": "composicion"},
            {"id": "r4", "origen_id": "c_ventana", "destino_id": "c_persiana", "tipo": "composicion"},
        ],
    })
    organizado = organizar_posiciones_modelo(m)
    coords = {c.nombre: (c.x, c.y) for c in organizado.clases}
    assert coords["Casa"][1] < coords["Ventana"][1] < coords["Persiana"][1]
    assert coords["Puerta"][1] == coords["Ventana"][1] == coords["Calefactor"][1]
    assert len({(c.x, c.y) for c in organizado.clases}) == 5

    # Con posiciones provenientes de una foto manuscrita conserva su mapa espacial sin solapes
    mano = normalizar_modelo_dict({
        "clases": [
            {"id": "v", "nombre": "Venta", "x": 365, "y": 265},
            {"id": "cu", "nombre": "Cuota", "x": 935, "y": 265},
            {"id": "cl", "nombre": "Cliente", "x": 308, "y": 499},
            {"id": "es", "nombre": "EstadoVenta", "x": 650, "y": 444},
            {"id": "tr", "nombre": "Transaccion", "x": 969, "y": 444},
            {"id": "ad", "nombre": "Adelanto", "x": 969, "y": 631},
        ],
        "relaciones": [],
    })
    mapa = organizar_posiciones_modelo(mano, preservar_posicion_relativa=True)
    pm = {c.nombre: (c.x, c.y) for c in mapa.clases}
    assert pm["Venta"][0] < pm["Cuota"][0]
    assert pm["Venta"][1] < pm["Cliente"][1]
    assert pm["Transaccion"][1] < pm["Adelanto"][1]
