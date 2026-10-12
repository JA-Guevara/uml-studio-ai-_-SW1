"""Fixtures compartidas de autenticación; definidas en el contrato de pruebas del plan."""
import pytest
from django.core.cache import cache
from django.test import Client


@pytest.fixture
def password_valida() -> str:
    """Contraseña que cumple los validadores de Django."""
    return "Diagrama-UML-2026"


@pytest.fixture
def crear_usuario(db, password_valida):
    """Fábrica de usuarios con get_user_model().objects.create_user."""
    from django.contrib.auth import get_user_model

    def _crear(
        correo: str = "ana@uagrm.edu.bo",
        nombre: str = "Ana Pérez",
        password: str | None = None,
        **campos,
    ):
        modelo = get_user_model()
        return modelo.objects.create_user(
            correo=correo,
            nombre=nombre,
            password=password or password_valida,
            **campos,
        )

    return _crear


@pytest.fixture
def cliente_csrf() -> Client:
    """Cliente de pruebas que exige token CSRF."""
    return Client(enforce_csrf_checks=True)


@pytest.fixture(autouse=True)
def limpiar_cache():
    """Vacia la caché antes de cada prueba."""
    cache.clear()
    yield
    cache.clear()
