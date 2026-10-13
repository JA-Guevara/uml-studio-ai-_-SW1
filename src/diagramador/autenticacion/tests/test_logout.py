"""Pruebas del caso de uso cerrar sesión (CU02, plan §7)."""
import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db

CLAVE = "Diagrama-UML-2026"
URL_LOGOUT = reverse("autenticacion:cerrar_sesion")
URL_LOGIN = reverse("autenticacion:iniciar_sesion")


def _autenticar(client, crear_usuario):
    usuario = crear_usuario()
    client.force_login(usuario)
    return usuario


def test_get_logout_da_405_y_la_sesion_sigue(client, crear_usuario):
    _autenticar(client, crear_usuario)
    respuesta = client.get(URL_LOGOUT)
    assert respuesta.status_code == 405
    assert "_auth_user_id" in client.session


def test_post_autenticado_cierra_sesion_y_muestra_mensaje(client, crear_usuario):
    _autenticar(client, crear_usuario)
    respuesta = client.post(URL_LOGOUT)
    assert respuesta.status_code == 302
    assert respuesta["Location"] == URL_LOGIN
    assert "_auth_user_id" not in client.session
    textos = [str(m) for m in respuesta.wsgi_request._messages]
    assert "Sesión cerrada." in textos


def test_post_sin_token_csrf_da_403(cliente_csrf, crear_usuario):
    usuario = crear_usuario()
    cliente_csrf.force_login(usuario)
    respuesta = cliente_csrf.post(URL_LOGOUT)
    assert respuesta.status_code == 403
    assert "_auth_user_id" in cliente_csrf.session


def test_post_sin_sesion_tambien_redirige(client):
    respuesta = client.post(URL_LOGOUT)
    assert respuesta.status_code == 302
    assert respuesta["Location"] == URL_LOGIN


def test_navbar_con_sesion_tiene_form_post_de_cerrar(client, crear_usuario):
    usuario = crear_usuario()
    client.force_login(usuario)
    html = client.get(reverse("inicio:inicio")).content.decode()
    assert f'action="{URL_LOGOUT}"' in html
    assert "<form" in html
    assert 'method="post"' in html.lower()
