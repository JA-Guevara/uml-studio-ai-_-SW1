"""Único lugar de diagramas que guarda las implementaciones que registran otras apps.

Las apps superiores llaman a diagramas.api.registrar_*() en su AppConfig.ready().
Así diagramas no importa a colaboracion, asistente_ia ni intercambio_xmi (sin ciclos).
"""
from __future__ import annotations

from diagramador.diagramas.domain.puertos import AsistenteModelos, ControlAcceso, ImportadorXMI

_control_acceso: ControlAcceso | None = None
_asistente_modelos: AsistenteModelos | None = None
_importador_xmi: ImportadorXMI | None = None


class PuertoNoRegistrado(RuntimeError):
    """Una app superior no registró su implementación al arrancar."""


def registrar_control_acceso(implementacion: ControlAcceso) -> None:
    global _control_acceso
    _control_acceso = implementacion


def registrar_asistente_modelos(implementacion: AsistenteModelos) -> None:
    global _asistente_modelos
    _asistente_modelos = implementacion


def registrar_importador_xmi(implementacion: ImportadorXMI) -> None:
    global _importador_xmi
    _importador_xmi = implementacion


def control_acceso() -> ControlAcceso:
    if _control_acceso is None:
        raise PuertoNoRegistrado("colaboracion no registró el control de acceso.")
    return _control_acceso


def asistente_modelos() -> AsistenteModelos:
    if _asistente_modelos is None:
        raise PuertoNoRegistrado("asistente_ia no registró la creación de modelos.")
    return _asistente_modelos


def importador_xmi() -> ImportadorXMI:
    if _importador_xmi is None:
        raise PuertoNoRegistrado("intercambio_xmi no registró el importador XMI.")
    return _importador_xmi
