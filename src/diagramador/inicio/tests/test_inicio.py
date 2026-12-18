"""Pruebas de la página de inicio y navegación (Plan Interfaz v2)."""
import pytest
from django.urls import reverse

from diagramador.inicio.templatetags.interfaz import iniciales

pytestmark = pytest.mark.django_db


def test_iniciales_filtro():
    """Verifica el cálculo de iniciales de usuario."""
    assert iniciales("Ana Pérez") == "AP"
    assert iniciales("Jose Garcia") == "JG"
    assert iniciales("Carlos") == "C"
    assert iniciales("") == "?"
    assert iniciales(None) == "?"


def test_get_inicio_visitante(client):
    """Visitante ve enlaces a registro y login, funciones, y no ve logout."""
    url = reverse("inicio:inicio")
    res = client.get(url)
    assert res.status_code == 200
    html = res.content.decode()

    # Enlaces de acceso
    assert reverse("autenticacion:registrar_usuario") in html
    assert reverse("autenticacion:iniciar_sesion") in html
    assert reverse("autenticacion:cerrar_sesion") not in html

    # Tarjetas de funciones y casos de uso
    assert "Lienzo UML 2.5" in html
    assert "CU05 · CU06" in html
    assert "CU07 · CU08" in html
    assert "CU13" in html

    # Accesibilidad y contratos
    assert 'aria-current="page"' in html
    assert 'href="#contenido"' in html
    assert 'hx-headers=' in html
    assert "alpine.min.js" in html


def test_orden_scripts_alpine_al_final(client):
    """Alpine.js debe ser el último script cargado para garantizar el registro de componentes."""
    res = client.get(reverse("inicio:inicio"))
    html = res.content.decode()
    pos_htmx = html.find("htmx.min.js")
    pos_global = html.find("global.js")
    pos_alpine = html.find("alpine.min.js")

    assert pos_htmx != -1
    assert pos_global != -1
    assert pos_alpine != -1
    assert pos_htmx < pos_global < pos_alpine


def test_inicio_con_sesion(client):
    """Usuario con sesión ve su nombre, avatar con iniciales y form de cierre de sesión."""
    from django.contrib.auth import get_user_model

    usuario = get_user_model().objects.create_user(
        correo="ana@uagrm.edu.bo",
        nombre="Ana Pérez",
        password="Diagrama-UML-2026",
    )
    client.force_login(usuario)

    res = client.get(reverse("inicio:inicio"))
    assert res.status_code == 200
    html = res.content.decode()

    assert "Hola, Ana Pérez" in html
    assert "AP" in html
    assert reverse("autenticacion:cerrar_sesion") in html
    assert 'method="post"' in html.lower()
    assert ">Ficha QR<" not in html


def test_panel_administracion_y_buscador_usuarios(client):
    from django.contrib.auth import get_user_model

    User = get_user_model()
    admin = User.objects.create_user(
        correo="jefe@uagrm.edu.bo", nombre="Admin UAGRM", password="Prueba-2026-test",
        is_staff=True, is_superuser=True,
    )
    normal = User.objects.create_user(
        correo="editor@uagrm.edu.bo", nombre="Carlos Editor", password="Prueba-2026-test",
    )

    # Usuario normal no entra al panel de administración
    client.force_login(normal)
    assert client.get(reverse("inicio:administracion")).status_code == 403
    # Pero sí puede buscar compañeros registrados por nombre o correo para invitar
    res_busq = client.get(reverse("autenticacion:buscar_usuarios") + "?q=Admin")
    assert res_busq.status_code == 200
    assert any(u["correo"] == "jefe@uagrm.edu.bo" for u in res_busq.json()["usuarios"])

    # Administrador sí entra, crea usuario sin SMTP y alterna rol global
    client.force_login(admin)
    assert client.get(reverse("inicio:administracion")).status_code == 200
    res_crear = client.post(reverse("inicio:admin_crear_usuario"), {
        "nombre": "Lucia Lectora", "correo": "lucia@uagrm.edu.bo", "password": "Clave-2026", "rol_global": "usuario",
    })
    assert res_crear.status_code == 302
    lucia = User.objects.get(correo="lucia@uagrm.edu.bo")
    assert not lucia.is_staff
    res_rol = client.post(reverse("inicio:admin_actualizar_usuario", args=[lucia.id]), {"accion": "alternar_admin"})
    assert res_rol.status_code == 302
    lucia.refresh_from_db()
    assert lucia.is_staff is True

