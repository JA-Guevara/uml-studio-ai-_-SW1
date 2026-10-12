"""Pruebas de las reglas del dominio de registro y acceso (sin base de datos)."""
import pytest

from diagramador.autenticacion.domain.errores import DatosRegistroInvalidos
from diagramador.autenticacion.domain.reglas_acceso import debe_bloquearse
from diagramador.autenticacion.domain.reglas_registro import (
    normalizar_correo,
    normalizar_nombre,
    validar_confirmacion,
    validar_nombre,
)


def test_normalizar_correo_quita_espacios_y_mayusculas():
    assert normalizar_correo("  Ana@UAGRM.edu.BO ") == "ana@uagrm.edu.bo"


def test_normalizar_correo_vacio_devuelve_vacio():
    assert normalizar_correo("") == ""
    assert normalizar_correo(None) == ""  # type: ignore[arg-type]


def test_normalizar_nombre_quita_espacios_repetidos():
    assert normalizar_nombre("  Ana   Pérez ") == "Ana Pérez"


def test_validar_nombre_corto_lanza_con_campo_nombre():
    with pytest.raises(DatosRegistroInvalidos) as exc:
        validar_nombre("A")
    assert exc.value.campo == "nombre"


def test_validar_nombre_largo_lanza_con_campo_nombre():
    with pytest.raises(DatosRegistroInvalidos) as exc:
        validar_nombre("A" * 121)
    assert exc.value.campo == "nombre"


def test_validar_nombre_valido_devuelve_normalizado():
    assert validar_nombre("  Ana   Pérez ") == "Ana Pérez"


def test_validar_confirmacion_distintas_lanza():
    with pytest.raises(DatosRegistroInvalidos) as exc:
        validar_confirmacion("clave-una", "clave-dos")
    assert exc.value.campo == "confirmacion"


def test_validar_confirmacion_iguales_no_lanza():
    validar_confirmacion("clave-una", "clave-una")


def test_debe_bloquearse_antes_del_limite():
    assert debe_bloquearse(4) is False


def test_debe_bloquearse_en_el_limite():
    assert debe_bloquearse(5) is True
