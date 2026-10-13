"""Pruebas del caso de uso registrar usuario (CU01, plan §7)."""
import uuid

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from diagramador.autenticacion.domain.errores import CorreoYaRegistrado
from diagramador.autenticacion.features.registrar_usuario.services import (
    DatosRegistro,
    RegistrarUsuarioService,
)

pytestmark = pytest.mark.django_db

CLAVE = "Diagrama-UML-2026"
URL_REGISTRO = reverse("autenticacion:registrar_usuario")


def test_create_user_normaliza_cifra_y_usa_uuid(crear_usuario):
    usuario = crear_usuario(correo="  Ana@UAGRM.edu.bo ", nombre="  Ana   Pérez ")
    assert usuario.correo == "ana@uagrm.edu.bo"
    assert usuario.nombre == "Ana Pérez"
    assert isinstance(usuario.id, uuid.UUID)
    assert usuario.is_active is True
    assert usuario.password.startswith("pbkdf2_sha256$")


def test_create_superuser_marca_staff_y_superuser():
    modelo = get_user_model()
    usuario = modelo.objects.create_superuser(
        "admin@uagrm.edu.bo", "Admin UAGRM", CLAVE
    )
    assert usuario.is_staff is True
    assert usuario.is_superuser is True


def test_registrar_crea_el_usuario():
    servicio = RegistrarUsuarioService()
    usuario = servicio.registrar(
        DatosRegistro(nombre="Ana Pérez", correo="ana@uagrm.edu.bo", password=CLAVE)
    )
    assert get_user_model().objects.filter(correo="ana@uagrm.edu.bo").exists()
    assert usuario.check_password(CLAVE)


def test_registrar_correo_existente_con_mayusculas_lanza(crear_usuario):
    crear_usuario()
    with pytest.raises(CorreoYaRegistrado):
        RegistrarUsuarioService().registrar(
            DatosRegistro(
                nombre="Ana Pérez", correo="ANA@uagrm.edu.bo", password="Otra-Clave-2026"
            )
        )


def test_repr_datos_registro_no_contiene_password():
    datos = DatosRegistro(nombre="Ana", correo="ana@uagrm.edu.bo", password="secreta-123")
    assert "secreta-123" not in repr(datos)


def test_get_registro_muestra_plantilla(client):
    respuesta = client.get(URL_REGISTRO)
    assert respuesta.status_code == 200
    assertTemplateUsed(respuesta, "autenticacion/registro.html")


def test_post_valido_crea_cuenta_y_redirige_a_login(client):
    respuesta = client.post(
        URL_REGISTRO,
        {
            "nombre": "Ana Pérez",
            "correo": "ana@uagrm.edu.bo",
            "password": CLAVE,
            "confirmacion": CLAVE,
        },
    )
    assert respuesta.status_code == 302
    assert respuesta["Location"] == reverse("autenticacion:iniciar_sesion")
    assert get_user_model().objects.filter(correo="ana@uagrm.edu.bo").exists()
    textos = [str(m) for m in respuesta.wsgi_request._messages]
    assert any(t.startswith("Cuenta creada.") for t in textos)


def test_post_contrasenas_distintas_marca_error(client):
    respuesta = client.post(
        URL_REGISTRO,
        {
            "nombre": "Ana Pérez",
            "correo": "ana@uagrm.edu.bo",
            "password": CLAVE,
            "confirmacion": "Otra-Clave-2026",
        },
    )
    assert respuesta.status_code == 200
    assert "Las contraseñas no coinciden." in respuesta.content.decode()
    assert not get_user_model().objects.filter(correo="ana@uagrm.edu.bo").exists()


def test_post_contrasena_debil_marca_error(client):
    respuesta = client.post(
        URL_REGISTRO,
        {
            "nombre": "Ana Pérez",
            "correo": "ana@uagrm.edu.bo",
            "password": "12345678",
            "confirmacion": "12345678",
        },
    )
    assert respuesta.status_code == 200
    assert respuesta.context["form"].errors.get("password")
    assert not get_user_model().objects.filter(correo="ana@uagrm.edu.bo").exists()


def test_post_correo_existente_marca_error_en_correo(client, crear_usuario):
    crear_usuario()
    respuesta = client.post(
        URL_REGISTRO,
        {
            "nombre": "Ana Pérez",
            "correo": "ana@uagrm.edu.bo",
            "password": CLAVE,
            "confirmacion": CLAVE,
        },
    )
    assert respuesta.status_code == 200
    errores = respuesta.context["form"].errors.get("correo", [])
    assert any("Ese correo ya está registrado." in e for e in errores)


def test_usuario_autenticado_no_puede_registrarse(client, crear_usuario):
    usuario = crear_usuario()
    client.force_login(usuario)
    respuesta = client.get(URL_REGISTRO)
    assert respuesta.status_code == 302
    assert respuesta["Location"] == reverse("inicio:inicio")
