"""Contratos Pydantic puros para la API móvil v1."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ErrorSalida(BaseModel):
    detalle: str


class UsuarioMovil(BaseModel):
    id: str
    nombre: str
    correo: str


class LoginEntrada(BaseModel):
    correo: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=1, max_length=200)
    dispositivo: str = Field(default="App Flutter", max_length=120)


class LoginSalida(BaseModel):
    token: str
    tipo: str = "Bearer"
    expira_en: str
    dispositivo: str
    usuario: UsuarioMovil
    actualizado_en: str


class MensajeOkSalida(BaseModel):
    ok: bool = True
    mensaje: str = "Listo."
    actualizado_en: str


class CambioPasswordEntrada(BaseModel):
    actual: str = Field(..., min_length=1, max_length=200)
    nueva: str = Field(..., min_length=1, max_length=200)


class PerfilSalida(BaseModel):
    usuario: UsuarioMovil
    expira_en: str
    dispositivo: str
    actualizado_en: str


class DiagramaResumenMovil(BaseModel):
    id: str
    slug: str
    titulo: str
    descripcion: str = ""
    rol: str
    propietario: str = ""
    revision: int
    total_clases: int
    total_relaciones: int
    total_notas: int
    fecha_creacion: str
    fecha_actualizacion: str


class ListaDiagramasSalida(BaseModel):
    diagramas: list[DiagramaResumenMovil]
    total: int
    actualizado_en: str


class DetalleDiagramaSalida(BaseModel):
    diagrama: DiagramaResumenMovil
    puede_editar: bool
    puntaje_qa: int
    hallazgos_qa: list[dict[str, Any]]
    svg: str
    modelo: dict[str, Any] = Field(default_factory=dict)
    miembros: list[dict[str, Any]] = Field(default_factory=list)
    actualizado_en: str


class VersionMovil(BaseModel):
    id: str
    numero: int
    nombre: str
    descripcion: str = ""
    tipo: str
    hash_contenido: str
    creado_por: str
    fecha_creacion: str


class ListaVersionesSalida(BaseModel):
    diagrama_id: str
    versiones: list[VersionMovil]
    total: int
    actualizado_en: str


class EventoActividadMovil(BaseModel):
    id: str = ""
    fecha: str
    participante: str
    usuario_id: str = ""
    origen: str
    accion: str
    resumen: str


class ListaActividadSalida(BaseModel):
    diagrama_id: str
    motor: str
    eventos: list[EventoActividadMovil]
    aportes_por_usuario: list[dict[str, Any]]
    total: int
    actualizado_en: str


class MensajeChatMovil(BaseModel):
    id: str
    canal: str
    rol: str
    autor_nombre: str
    es_mio: bool
    contenido: str
    motor: str = ""
    proactivo: bool = False
    fecha: str
    solicitud_id: str | None = None
    estado_acciones: str | None = None
    acciones: list[dict[str, Any]] = Field(default_factory=list)


class ParticipanteChatMovil(BaseModel):
    id: str
    nombre: str
    etiqueta: str
    rol: str
    es_ia: bool = False


class ListaChatSalida(BaseModel):
    diagrama_id: str
    canal: str
    mensajes: list[MensajeChatMovil]
    participantes: list[ParticipanteChatMovil]
    actualizado_en: str


class EnviarChatEntrada(BaseModel):
    mensaje: str = Field(..., min_length=1, max_length=2000)
    canal: str = Field(default="grupal")
    tipo: str = Field(default="mensaje_equipo")
    id_local: str | None = Field(default=None, max_length=120)


class EnviarChatSalida(BaseModel):
    diagrama_id: str
    canal: str
    modo: str
    respuesta: str = ""
    motor: str = ""
    mensaje_usuario_id: str | None = None
    mensaje_ia_id: str | None = None
    solicitud_id: str | None = None
    acciones: list[dict[str, Any]] = Field(default_factory=list)
    actualizado_en: str


class ConfirmarChatEntrada(BaseModel):
    solicitud_id: str = Field(..., min_length=1, max_length=64)
    decision: str = Field(..., pattern="^(confirmar|rechazar)$")


class ConfirmarChatSalida(BaseModel):
    ok: bool
    estado: str
    revision: int | None = None
    resumenes: list[str] = Field(default_factory=list)
    actualizado_en: str


class NotificacionMovil(BaseModel):
    id: str
    diagrama_id: str | None = None
    tipo: str
    titulo: str
    cuerpo: str = ""
    enlace: str = ""
    leida: bool
    fecha_creacion: str


class InvitacionMovil(BaseModel):
    id: str
    diagrama_id: str
    diagrama_titulo: str
    rol: str
    mensaje: str = ""
    remitente_nombre: str
    expira_en: str
    fecha_creacion: str


class BandejaMovilSalida(BaseModel):
    notificaciones: list[NotificacionMovil]
    invitaciones: list[InvitacionMovil]
    no_leidas: int
    actualizado_en: str


class ResponderInvitacionEntrada(BaseModel):
    decision: str = Field(..., pattern="^(aceptar|rechazar)$")


class ComparacionVersionSalida(BaseModel):
    desde: str
    hasta: str
    diferencia: dict[str, Any]
