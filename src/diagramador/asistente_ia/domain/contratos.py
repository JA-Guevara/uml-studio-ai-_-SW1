"""Contratos Pydantic estrictos para el asistente IA (PAQ-04)."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

TIPOS_ACCION_PERMITIDOS = (
    "crear_clase",
    "renombrar_clase",
    "eliminar_clase",
    "agregar_atributo",
    "eliminar_atributo",
    "agregar_metodo",
    "eliminar_metodo",
    "crear_relacion",
    "actualizar_relacion",
    "eliminar_relacion",
    "agregar_nota",
    "especificar_metodo",
)


class AccionPlanificada(BaseModel):
    tipo: str
    explicacion: str = ""
    datos: dict = Field(default_factory=dict)

    def a_operacion_diagrama(self) -> dict:
        """Traduce el contrato IA al dominio UML sin pisar el tipo de dato del atributo."""
        datos = dict(self.datos)
        tipo = {
            "agregar_atributo": "crear_atributo",
            "agregar_metodo": "crear_metodo",
            "agregar_nota": "crear_nota",
            "especificar_metodo": "actualizar_especificacion_metodo",
        }.get(self.tipo, self.tipo)
        if self.tipo == "renombrar_clase":
            datos["clase"] = datos.get("actual")
            datos["nuevo_nombre"] = datos.get("nuevo")
        return {"tipo": tipo, "datos": datos}


class ResultadoIA(BaseModel):
    modo: Literal["ops", "question", "message"] = "message"
    respuesta: str
    acciones: list[AccionPlanificada] = Field(default_factory=list)
    motor: str = "reglas"
    intencion: str = "conversacion"
    fuentes_rag: list[str] = Field(default_factory=list)


class ContextoConversacionIA(BaseModel):
    diagrama_id: str
    titulo_diagrama: str
    mensaje_usuario: str
    usuario_nombre: str
    canal: Literal["grupal", "privado"] = "grupal"
    participantes: list[str] = Field(default_factory=list)
    modelo: dict = Field(default_factory=dict)
    validacion: dict = Field(default_factory=dict)
    actividad_equipo: dict = Field(default_factory=dict)
    historial: list[dict] = Field(default_factory=list)
    fragmentos_rag: list[dict] = Field(default_factory=list)
