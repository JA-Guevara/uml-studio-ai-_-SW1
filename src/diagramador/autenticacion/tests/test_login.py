"""Pruebas del caso de uso iniciar sesión (CU02, plan §7)."""
import pytest
from django.urls import reverse

from diagramador.autenticacion.infrastructure.intentos_acceso import RegistroIntentos

pytestmark = pytest.mark.django_db

CLAVE = "Diagrama-UML-2026"
URL_LOGIN = reverse("autenticacion:iniciar_sesion")


def _post(client, correo="ana@uagrm.edu.bo", password=CLAVE, **extra):
    return client.post(URL_LOGIN, {"correo": correo, "password": password, **extra})


def test_get_login_muestra_plantilla(client):
    respuesta = client.get(URL_LOGIN)
    assert respuesta.status_code == 200
    assertTemplateUsed(respuesta, "autenticacion/login.html")


def test_post_correcto_crea_sesion_y_redirige(client, crear_usuario):
    crear_usuario()
    respuesta = _post(client)
    assert respuesta.status_code == 302
    assert respuesta["Location"] == reverse("inicio:inicio")
    assert "_auth_user_id" in client.session


def test_clave_de_sesion_cambia_al_iniciar(client, crear_usuario):
    crear_usuario()
    client.get(URL_LOGIN)
    clave_antes = client.session.session_key
    _post(client)
    clave_despues = client.session.session_key
    assert clave_antes != clave_despues


def test_contrasena_mala_da_error_generico(client, crear_usuario):
    crear_usuario()
    respuesta = _post(client, password="Clave-Erronea-2026")
    assert respuesta.status_code == 200
    assert "Correo o contraseña incorrectos." in respuesta.content.decode()
    assert "_auth_user_id" not in client.session


def test_usuario_inactivo_da_mismo_mensaje(client, crear_usuario):
    usuario = crear_usuario()
    usuario.is_active = False
    usuario.save()
    respuesta = _post(client)
    assert respuesta.status_code == 200
    assert "Correo o contraseña incorrectos." in respuesta.content.decode()


def test_correo_con_mayusculas_inicia_sesion(client, crear_usuario):
    crear_usuario()
    respuesta = _post(client, correo="ANA@UAGRM.edu.bo")
    assert respuesta.status_code == 302
    assert "_auth_user_id" in client.session


def test_cinco_fallos_bloquean_el_sexto_intento(client, crear_usuario):
    crear_usuario()
    for _ in range(5):
        _post(client, password="Clave-Erronea-2026")
    respuesta = _post(client)  # aun con la contraseña correcta
    assert respuesta.status_code == 429
    assert "Demasiados intentos fallidos." in respuesta.content.decode()
    assert "15 minutos" in respuesta.content.decode()
    assert "_auth_user_id" not in client.session


def test_login_correcto_reinicia_el_contador(client, crear_usuario):
    crear_usuario()
    for _ in range(4):
        _post(client, password="Clave-Erronea-2026")
    _post(client)
    intentos = RegistroIntentos()
    assert intentos.fallos("ana@uagrm.edu.bo") == 0


def test_next_seguro_se_respeta_y_externo_se_ignora(client, crear_usuario):
    crear_usuario()
    respuesta = _post(client, next="/diagramas/")
    assert respuesta["Location"] == "/diagramas/"
    client.logout()
    respuesta = _post(client, next="https://evil.example")
    assert respuesta["Location"] == reverse("inicio:inicio")


def test_clave_de_intentos_no_guarda_correo_en_claro():
    registro = RegistroIntentos()
    clave = registro._clave("ana@uagrm.edu.bo")
    assert "ana@uagrm.edu.bo" not in clave
    assert clave.startswith(RegistroIntentos.PREFIJO)
