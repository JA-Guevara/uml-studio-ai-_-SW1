"""Errores de dominio de asistente_ia (PAQ-04)."""
from __future__ import annotations


class ErrorAsistenteIA(Exception):
    """Error base del asistente IA."""


class PermisoIADenegado(ErrorAsistenteIA):
    """El usuario no tiene permisos para usar el asistente en este diagrama."""


class ProveedorIANoDisponible(ErrorAsistenteIA):
    """Ningún proveedor de IA configurado pudo responder."""


class ConsultaIACancelada(ErrorAsistenteIA):
    """El usuario canceló una respuesta provisional antes de persistirla."""


class SolicitudAccionInvalida(ErrorAsistenteIA):
    """La solicitud de acciones no existe, ya fue resuelta o es inválida."""


class AudioInvalido(ErrorAsistenteIA):
    """El audio enviado no es válido o el transcriptor local no está disponible."""


class ImagenInvalida(ErrorAsistenteIA):
    """La imagen enviada no es válida o excede el tamaño permitido."""
