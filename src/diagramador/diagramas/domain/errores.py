"""Errores del negocio de diagramas. Python puro: sin Django."""
from __future__ import annotations


class ErrorDiagramas(Exception):
    """Error base del dominio de diagramas."""

    codigo = "ERROR_DIAGRAMAS"
    estado_http = 400

    def __init__(self, mensaje: str, *, codigo: str | None = None, estado_http: int | None = None):
        super().__init__(mensaje)
        self.mensaje = mensaje
        if codigo:
            self.codigo = codigo
        if estado_http:
            self.estado_http = estado_http


class DiagramaNoEncontrado(ErrorDiagramas):
    codigo = "DIAGRAMA_NO_ENCONTRADO"
    estado_http = 404


class SinPermisoDiagrama(ErrorDiagramas):
    codigo = "SIN_PERMISO_DIAGRAMA"
    estado_http = 403


class ModeloUMLInvalido(ErrorDiagramas):
    codigo = "MODELO_UML_INVALIDO"
    estado_http = 400


class NombreClaseDuplicado(ErrorDiagramas):
    codigo = "NOMBRE_CLASE_DUPLICADO"
    estado_http = 409


class VersionNoEncontrada(ErrorDiagramas):
    codigo = "VERSION_NO_ENCONTRADA"
    estado_http = 404


class VersionDuplicada(ErrorDiagramas):
    codigo = "VERSION_DUPLICADA"
    estado_http = 409


class ElementoBloqueadoError(ErrorDiagramas):
    codigo = "ELEMENTO_BLOQUEADO"
    estado_http = 423


class ConflictoRevision(ErrorDiagramas):
    codigo = "CONFLICTO_REVISION"
    estado_http = 409
