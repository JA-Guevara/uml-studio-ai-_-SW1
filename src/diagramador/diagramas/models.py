"""Reexporta los modelos de infrastructure/models para que Django los descubra."""
from diagramador.diagramas.infrastructure.models import Diagrama, VersionDiagrama

__all__ = ["Diagrama", "VersionDiagrama"]
