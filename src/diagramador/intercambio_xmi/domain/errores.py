"""Errores del paquete intercambio_xmi (PAQ-05)."""
from __future__ import annotations


class ErrorXMI(Exception):
    """Error base del intercambio XMI."""


class XMIMalFormado(ErrorXMI):
    """El archivo XML/XMI está corrupto, vacío o no contiene elementos UML."""


class PermisoXMIDenegado(ErrorXMI):
    """El usuario no tiene permisos para importar o exportar este diagrama."""
