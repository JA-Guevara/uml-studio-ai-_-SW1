"""Pruebas del endpoint de validación en vivo HTMX (Plan Interfaz v2)."""
import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

pytestmark = pytest.mark.django_db


def test_post_correo_existente_muestra_error(client, crear_usuario):
    """Correo ya registrado devuelve 200 con el mensaje de contrato y enlace a login."""
    crear_usuario(correo="registrado@uagrm.edu.bo")
    url = reverse("autenticacion:validar_campo_registro", kwargs={"campo": "correo"})
    res = client.post(url, {"correo": "registrado@uagrm.edu.bo"})
    assert res.status_code == 200
    html = res.content.decode()
    assert "Ese correo ya está registrado." in html
    assert reverse("autenticacion:iniciar_sesion") in html


def test_post_correo_disponible_muestra_ok(client):
    """Correo no registrado devuelve 'Correo disponible'."""
    url = reverse("autenticacion:validar_campo_registro", kwargs={"campo": "correo"})
    res = client.post(url, {"correo": "nuevo@uagrm.edu.bo"})
    assert res.status_code == 200
    html = res.content.decode()
    assert "Correo disponible" in html


def test_post_correo_formato_invalido(client):
    """Correo con formato inválido devuelve error de validación."""
    url = reverse("autenticacion:validar_campo_registro", kwargs={"campo": "correo"})
    res = client.post(url, {"correo": "no-es-correo"})
    assert res.status_code == 200
    html = res.content.decode()
    assert "campo__error" in html


def test_post_nombre_valido(client):
    """Nombre válido devuelve mensaje de éxito."""
    url = reverse("autenticacion:validar_campo_registro", kwargs={"campo": "nombre"})
    res = client.post(url, {"nombre": "Ana Pérez"})
    assert res.status_code == 200
    html = res.content.decode()
    assert "Nombre válido" in html


def test_post_nombre_invalido(client):
    """Nombre de 1 caracter devuelve error de dominio."""
    url = reverse("autenticacion:validar_campo_registro", kwargs={"campo": "nombre"})
    res = client.post(url, {"nombre": "A"})
    assert res.status_code == 200
    html = res.content.decode()
    assert "campo__error" in html


def test_post_campo_no_permitido_da_404(client):
    """No se permite validar contraseñas u otros campos arbitrarios en este endpoint."""
    url = reverse("autenticacion:validar_campo_registro", kwargs={"campo": "password"})
    res = client.post(url, {"password": "SecretPassword123*"})
    assert res.status_code == 404


def test_get_validar_da_405(client):
    """El endpoint solo acepta POST."""
    url = reverse("autenticacion:validar_campo_registro", kwargs={"campo": "correo"})
    res = client.get(url)
    assert res.status_code == 405


def test_post_sin_csrf_da_403(cliente_csrf):
    """El endpoint requiere protección CSRF."""
    url = reverse("autenticacion:validar_campo_registro", kwargs={"campo": "correo"})
    res = cliente_csrf.post(url, {"correo": "test@uagrm.edu.bo"})
    assert res.status_code == 403


def test_validacion_no_crea_usuarios(client):
    """Validar en vivo no altera la persistencia."""
    conteo_inicial = get_user_model().objects.count()
    url = reverse("autenticacion:validar_campo_registro", kwargs={"campo": "correo"})
    client.post(url, {"correo": "temporal@uagrm.edu.bo"})
    assert get_user_model().objects.count() == conteo_inicial
