"""La actividad persistente se asocia al diagrama y autor correctos."""
import pytest
from django.contrib.auth import get_user_model

from diagramador.bitacora.api import actividad_reciente_diagrama
from diagramador.diagramas import api as diagramas_api

pytestmark = pytest.mark.django_db


def test_eventos_de_crear_y_modificar_y_resumen_de_aportes():
    usuario = get_user_model().objects.create_user(correo="aporte@example.test", nombre="Ana", password="Prueba-2026-test")
    d1 = diagramas_api.crear_diagrama_desde_modelo(usuario.id, "Diagrama uno", {})["id"]
    d2 = diagramas_api.crear_diagrama_desde_modelo(usuario.id, "Diagrama dos", {})["id"]
    diagramas_api.aplicar_cambios(d1, [{"tipo": "crear_nota", "datos": {"texto": "Nota nueva"}}], usuario_id=usuario.id)
    actividad = actividad_reciente_diagrama(d1)
    assert {e["accion"] for e in actividad["eventos"]} >= {"CREAR_DIAGRAMA", "APLICAR_CAMBIOS_UML"}
    assert all(e["diagrama_id"] == d1 for e in actividad["eventos"])
    assert all(e["diagrama_id"] != d2 for e in actividad["eventos"])
    assert actividad["aportes_por_usuario"][0]["usuario_id"] == str(usuario.id)
    assert actividad["aportes_por_usuario"][0]["total_cambios"] >= 2


def test_bitacora_global_del_sistema_y_pantalla_unificada_acceso_qr(client):
    from django.urls import reverse

    usuario = get_user_model().objects.create_user(
        correo="global@example.test", nombre="Carlos", password="Prueba-2026-test"
    )
    client.force_login(usuario)
    d1 = diagramas_api.crear_diagrama_desde_modelo(usuario.id, "Proyecto Global", {})["id"]

    res_bit = client.get(reverse("bitacora:sistema"))
    assert res_bit.status_code == 200
    assert "Proyecto Global" in res_bit.content.decode()

    res_acc = client.get(reverse("colaboracion:colaboradores", kwargs={"diagrama_id": d1}))
    assert res_acc.status_code == 200
    html = res_acc.content.decode()
    assert "Enlaces y código QR" in html
    assert "Invitar integrante por correo" in html
