"""Pruebas de la interfaz visual y accesibilidad en login y registro (Plan Interfaz v2)."""
import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db


def test_login_carga_estaticos_y_componentes(client):
    """Verifica que login cargue autenticacion.css, acceso.js y los componentes de Alpine."""
    url = reverse("autenticacion:iniciar_sesion")
    res = client.get(url)
    assert res.status_code == 200
    html = res.content.decode()

    assert "autenticacion.css" in html
    assert "acceso.js" in html
    assert "campoPassword()" in html
    assert "Mostrar contraseña" in html
    assert 'aria-describedby="id_correo-feedback"' in html
    assert 'aria-describedby="id_password-feedback"' in html


def test_error_credenciales_muestra_alerta(client):
    """Credenciales erróneas muestran la alerta roja accesible."""
    url = reverse("autenticacion:iniciar_sesion")
    res = client.post(url, {"correo": "inexistente@uagrm.edu.bo", "password": "ClaveIncorrecta1*"})
    assert res.status_code == 200
    html = res.content.decode()

    assert "alerta--error" in html
    assert 'role="alert"' in html


def test_registro_contiene_htmx_y_fortaleza(client):
    """El formulario de registro incluye enlaces HTMX de validación, indicador de fortaleza y coincidencia."""
    url = reverse("autenticacion:registrar_usuario")
    res = client.get(url)
    assert res.status_code == 200
    html = res.content.decode()

    # Validación en vivo con HTMX
    assert reverse("autenticacion:validar_campo_registro", kwargs={"campo": "nombre"}) in html
    assert reverse("autenticacion:validar_campo_registro", kwargs={"campo": "correo"}) in html

    # Indicador de seguridad y coincidencia
    assert "fortaleza" in html
    assert "coincidenciaPassword()" in html
    assert 'aria-describedby="id_nombre-feedback"' in html
    assert 'aria-describedby="id_correo-feedback"' in html
