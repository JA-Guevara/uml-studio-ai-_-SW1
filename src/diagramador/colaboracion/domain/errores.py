"""Errores de dominio de colaboracion (PAQ-03)."""
from __future__ import annotations


class ErrorColaboracion(Exception):
    """Base de errores del paquete de colaboración."""


class PermisoColaboracionDenegado(ErrorColaboracion):
    """El usuario no tiene permisos suficientes para la operación."""


class InvitacionInvalida(ErrorColaboracion):
    """La invitación no existe, expiró o ya fue respondida."""


class EnlaceCompartidoInvalido(ErrorColaboracion):
    """El enlace compartido no existe, fue revocado, expiró o agotó sus usos."""


class ColaboradorInvalido(ErrorColaboracion):
    """Error de negocio al gestionar un colaborador."""
