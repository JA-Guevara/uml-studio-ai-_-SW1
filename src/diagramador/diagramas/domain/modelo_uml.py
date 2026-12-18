"""Modelo UML 2.5 completo + especificación funcional de métodos. Python puro."""
from __future__ import annotations

import hashlib
import json
import unicodedata
import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

VisibilidadUML = Literal["+", "-", "#", "~"]
TipoElementoUML = Literal["clase", "interfaz", "abstracta", "enumeracion"]
TipoRelacionUML = Literal[
    "asociacion",
    "dirigida",
    "herencia",
    "realizacion",
    "agregacion",
    "composicion",
    "dependencia",
]
TipoOperacionMetodo = Literal[
    "query",
    "create",
    "update",
    "delete",
    "calculation",
    "business_action",
]
ExposicionMetodo = Literal["internal", "api", "user_action"]
TipoReglaNegocio = Literal[
    "required",
    "range",
    "length",
    "pattern",
    "exists_by_id",
    "unique_by_fields",
    "state_transition",
    "calculation",
    "custom",
]

TIPOS_DATO_ESTANDAR = {
    "string",
    "str",
    "text",
    "char",
    "character",
    "int",
    "integer",
    "short",
    "byte",
    "long",
    "double",
    "float",
    "decimal",
    "bigdecimal",
    "boolean",
    "bool",
    "date",
    "time",
    "datetime",
    "localdate",
    "localtime",
    "localdatetime",
    "uuid",
    "void",
    "list",
    "set",
    "map",
    "byte[]",
    "object",
}

MAPA_VISIBILIDAD = {
    "+": "+",
    "-": "-",
    "#": "#",
    "~": "~",
    "public": "+",
    "publico": "+",
    "private": "-",
    "privado": "-",
    "protected": "#",
    "protegido": "#",
    "package": "~",
    "paquete": "~",
}

MAPA_ELEMENTO = {
    "clase": "clase",
    "class": "clase",
    "interfaz": "interfaz",
    "interface": "interfaz",
    "abstracta": "abstracta",
    "abstract": "abstracta",
    "abstract_class": "abstracta",
    "enumeracion": "enumeracion",
    "enum": "enumeracion",
    "enumeration": "enumeracion",
}

MAPA_RELACION = {
    "asociacion": "asociacion",
    "association": "asociacion",
    "dirigida": "dirigida",
    "directed": "dirigida",
    "directed_association": "dirigida",
    "herencia": "herencia",
    "inheritance": "herencia",
    "generalization": "herencia",
    "realizacion": "realizacion",
    "realization": "realizacion",
    "implementation": "realizacion",
    "agregacion": "agregacion",
    "aggregation": "agregacion",
    "composicion": "composicion",
    "composition": "composicion",
    "dependencia": "dependencia",
    "dependency": "dependencia",
}


def nuevo_id(prefijo: str = "el") -> str:
    return f"{prefijo}_{uuid.uuid4().hex[:10]}"


class ParametroUML(BaseModel):
    model_config = ConfigDict(extra="ignore")

    nombre: str = Field(min_length=1, max_length=80)
    tipo: str = Field(default="String", max_length=80)
    requerido: bool = True
    valor_defecto: str | None = None


class ReglaNegocioMetodo(BaseModel):
    """Regla verificable asociada a un método UML para compilación Spring/Flutter."""

    model_config = ConfigDict(extra="ignore")

    codigo: str = Field(default_factory=lambda: nuevo_id("reg"), max_length=80)
    tipo: TipoReglaNegocio = "required"
    descripcion: str = Field(default="", max_length=400)
    campos: list[str] = Field(default_factory=list)
    minimo: float | None = None
    maximo: float | None = None
    patron: str | None = None
    codigo_error: str = Field(default="REGLA_NEGOCIO_INCUMPLIDA", max_length=80)
    severidad: Literal["error", "warning"] = "error"


class EspecificacionMetodoUML(BaseModel):
    """Especificación funcional de método (nota manuscrita del docente + Fase 4 2P)."""

    model_config = ConfigDict(extra="ignore")

    descripcion_funcional: str = Field(default="", max_length=1000)
    tipo_operacion: TipoOperacionMetodo = "business_action"
    exposicion: ExposicionMetodo = "user_action"
    metodo_http: Literal["GET", "POST", "PUT", "PATCH", "DELETE"] = "POST"
    ruta: str = Field(default="", max_length=200)
    precondiciones: list[str] = Field(default_factory=list)
    postcondiciones: list[str] = Field(default_factory=list)
    reglas_negocio: list[ReglaNegocioMetodo] = Field(default_factory=list)
    efectos_secundarios: list[str] = Field(default_factory=list)
    permisos: list[str] = Field(default_factory=list)
    entidades_relacionadas: list[str] = Field(default_factory=list)
    confirmacion_requerida: bool = False
    mensaje_exito: str = Field(default="", max_length=240)
    estado_preparacion: Literal["vacio", "borrador", "listo"] = "borrador"


class AtributoUML(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(default_factory=lambda: nuevo_id("atr"))
    nombre: str = Field(min_length=1, max_length=80)
    tipo: str = Field(default="String", max_length=80)
    visibilidad: VisibilidadUML = "-"
    requerido: bool = False
    es_estatico: bool = False
    es_clave_primaria: bool = False
    valor_inicial: str | None = None
    multiplicidad: str | None = None


class MetodoUML(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(default_factory=lambda: nuevo_id("met"))
    nombre: str = Field(min_length=1, max_length=80)
    tipo_retorno: str = Field(default="void", max_length=80)
    visibilidad: VisibilidadUML = "+"
    es_estatico: bool = False
    es_abstracto: bool = False
    parametros: list[ParametroUML] = Field(default_factory=list)
    especificacion: EspecificacionMetodoUML | None = None

    def firma(self) -> str:
        params = ", ".join(f"{p.nombre}: {p.tipo}" for p in self.parametros)
        return f"{self.visibilidad} {self.nombre}({params}): {self.tipo_retorno}"


class ClaseUML(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(default_factory=lambda: nuevo_id("cls"))
    nombre: str = Field(min_length=1, max_length=100)
    tipo_elemento: TipoElementoUML = "clase"
    estereotipo: str = Field(default="", max_length=60)
    descripcion: str = Field(default="", max_length=500)
    x: float = 120.0
    y: float = 100.0
    ancho: float = 230.0
    alto: float = 150.0
    atributos: list[AtributoUML] = Field(default_factory=list)
    metodos: list[MetodoUML] = Field(default_factory=list)
    valores_enum: list[str] = Field(default_factory=list)


class RelacionUML(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(default_factory=lambda: nuevo_id("rel"))
    origen_id: str = Field(min_length=1)
    destino_id: str = Field(min_length=1)
    tipo: TipoRelacionUML = "asociacion"
    etiqueta: str = Field(default="", max_length=120)
    multiplicidad_origen: str = Field(default="", max_length=20)
    multiplicidad_destino: str = Field(default="", max_length=20)
    rol_origen: str = Field(default="", max_length=60)
    rol_destino: str = Field(default="", max_length=60)
    clase_asociativa_id: str | None = None


class NotaUML(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str = Field(default_factory=lambda: nuevo_id("not"))
    texto: str = Field(default="Nota UML", max_length=1000)
    x: float = 120.0
    y: float = 420.0
    ancho: float = 210.0
    alto: float = 95.0
    conectada_a_id: str | None = None


class ModeloUML(BaseModel):
    model_config = ConfigDict(extra="ignore")

    esquema_version: int = 2
    clases: list[ClaseUML] = Field(default_factory=list)
    relaciones: list[RelacionUML] = Field(default_factory=list)
    notas: list[NotaUML] = Field(default_factory=list)
    metadatos: dict = Field(default_factory=dict)

    def a_dict(self) -> dict:
        return self.model_dump(mode="json")

    def hash_canonico(self) -> str:
        crudo = json.dumps(self.a_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        return hashlib.sha256(crudo.encode("utf-8")).hexdigest()

    def buscar_clase_por_id(self, clase_id: str) -> ClaseUML | None:
        return next((c for c in self.clases if c.id == clase_id), None)

    def buscar_clase_por_nombre(self, nombre: str) -> ClaseUML | None:
        objetivo = nombre.strip().casefold()
        return next((c for c in self.clases if c.nombre.strip().casefold() == objetivo), None)


def _clave_normalizada(valor: str | None) -> str:
    sin_tildes = "".join(
        c for c in unicodedata.normalize("NFKD", str(valor or "")) if not unicodedata.combining(c)
    )
    return sin_tildes.strip().lower()


def normalizar_visibilidad(valor: str | None, default: VisibilidadUML = "-") -> VisibilidadUML:
    if not valor:
        return default
    return MAPA_VISIBILIDAD.get(_clave_normalizada(valor), default)  # type: ignore[return-value]


def normalizar_tipo_elemento(valor: str | None) -> TipoElementoUML:
    if not valor:
        return "clase"
    return MAPA_ELEMENTO.get(_clave_normalizada(valor), "clase")  # type: ignore[return-value]


def normalizar_tipo_relacion(valor: str | None) -> TipoRelacionUML:
    if not valor:
        return "asociacion"
    return MAPA_RELACION.get(_clave_normalizada(valor), "asociacion")  # type: ignore[return-value]


def normalizar_modelo_dict(raw: dict | None) -> ModeloUML:
    """Convierte cualquier dict (vacío o heredado) en un ModeloUML 2.5 normalizado."""
    if not isinstance(raw, dict):
        return ModeloUML()
    datos = dict(raw)
    clases_norm = []
    for item in datos.get("clases", []) or []:
        if not isinstance(item, dict):
            continue
        copia = dict(item)
        copia["tipo_elemento"] = normalizar_tipo_elemento(copia.get("tipo_elemento"))
        atributos = []
        for atr in copia.get("atributos", []) or []:
            if isinstance(atr, dict) and atr.get("nombre"):
                a = dict(atr)
                a["visibilidad"] = normalizar_visibilidad(a.get("visibilidad"), "-")
                atributos.append(a)
        copia["atributos"] = atributos
        metodos = []
        for met in copia.get("metodos", []) or []:
            if isinstance(met, dict) and met.get("nombre"):
                m = dict(met)
                m["visibilidad"] = normalizar_visibilidad(m.get("visibilidad"), "+")
                metodos.append(m)
        copia["metodos"] = metodos
        clases_norm.append(copia)
    relaciones_norm = []
    for rel in datos.get("relaciones", []) or []:
        if not isinstance(rel, dict):
            continue
        r = dict(rel)
        r["tipo"] = normalizar_tipo_relacion(r.get("tipo"))
        if r.get("origen_id") and r.get("destino_id"):
            relaciones_norm.append(r)
    return ModeloUML.model_validate({
        "esquema_version": 2,
        "clases": clases_norm,
        "relaciones": relaciones_norm,
        "notas": datos.get("notas", []) or [],
        "metadatos": datos.get("metadatos", {}) or {},
    })


PLANTILLAS_CATALOGO: dict[str, dict] = {
    "vacio": {
        "nombre": "Diagrama en blanco",
        "descripcion": "Lienzo limpio listo para diseñar desde cero o con el asistente de IA.",
        "etiqueta": "Libre",
    },
    "academico": {
        "nombre": "Gestión académica (Inscripciones)",
        "descripcion": "Estudiante, Curso, Docente e Inscripción como clase asociativa con regla de cupo.",
        "etiqueta": "Clase asociativa",
    },
    "ventas": {
        "nombre": "Comercio y Pedidos",
        "descripcion": "Cliente, Pedido, DetallePedido (composición), Producto, Categoría y Enum EstadoPedido.",
        "etiqueta": "Composición + Enum",
    },
    "salud": {
        "nombre": "Clínica y Citas Médicas",
        "descripcion": "Herencia Persona → Paciente / Médico, Cita con regla de confirmación e HistoriaClínica.",
        "etiqueta": "Herencia + Reglas",
    },
}


def construir_plantilla(clave: str) -> ModeloUML:
    """Construye un ModeloUML rico y listo para demostrar validación, XMI y generación."""
    clave_limpia = (clave or "vacio").strip().lower()
    if clave_limpia == "academico":
        return ModeloUML(
            clases=[
                ClaseUML(
                    id="cls_estudiante",
                    nombre="Estudiante",
                    x=80,
                    y=90,
                    atributos=[
                        AtributoUML(id="atr_est_id", nombre="id", tipo="UUID", es_clave_primaria=True, requerido=True),
                        AtributoUML(id="atr_est_reg", nombre="registro", tipo="String", requerido=True),
                        AtributoUML(id="atr_est_nom", nombre="nombre", tipo="String", requerido=True),
                        AtributoUML(id="atr_est_cor", nombre="correo", tipo="String", requerido=True),
                    ],
                    metodos=[],
                ),
                ClaseUML(
                    id="cls_curso",
                    nombre="Curso",
                    x=520,
                    y=90,
                    atributos=[
                        AtributoUML(id="atr_cur_id", nombre="id", tipo="UUID", es_clave_primaria=True, requerido=True),
                        AtributoUML(id="atr_cur_cod", nombre="codigo", tipo="String", requerido=True),
                        AtributoUML(id="atr_cur_nom", nombre="nombre", tipo="String", requerido=True),
                        AtributoUML(id="atr_cur_cup", nombre="cupoMaximo", tipo="Integer", requerido=True),
                    ],
                    metodos=[
                        MetodoUML(
                            id="met_cur_disp",
                            nombre="verificarCupo",
                            tipo_retorno="Boolean",
                            parametros=[ParametroUML(nombre="cantidadSolicitada", tipo="Integer", requerido=True)],
                            especificacion=EspecificacionMetodoUML(
                                descripcion_funcional="Comprueba si el curso dispone de cupo suficiente.",
                                tipo_operacion="query",
                                exposicion="user_action",
                                metodo_http="GET",
                                ruta="/api/cursos/{id}/verificar-cupo",
                                precondiciones=["cantidadSolicitada > 0"],
                                postcondiciones=["Retorna true si hay cupos disponibles"],
                                reglas_negocio=[
                                    ReglaNegocioMetodo(
                                        codigo="CUPO_POSITIVO",
                                        tipo="range",
                                        descripcion="La cantidad solicitada debe ser al menos 1.",
                                        campos=["cantidadSolicitada"],
                                        minimo=1,
                                        codigo_error="CANTIDAD_INVALIDA",
                                    )
                                ],
                                mensaje_exito="Cupo verificado",
                                estado_preparacion="listo",
                            ),
                        )
                    ],
                ),
                ClaseUML(
                    id="cls_inscripcion",
                    nombre="Inscripcion",
                    x=300,
                    y=310,
                    atributos=[
                        AtributoUML(id="atr_ins_id", nombre="id", tipo="UUID", es_clave_primaria=True, requerido=True),
                        AtributoUML(id="atr_ins_fec", nombre="fechaInscripcion", tipo="LocalDate", requerido=True),
                        AtributoUML(id="atr_ins_not", nombre="notaFinal", tipo="Double", requerido=False),
                    ],
                    metodos=[
                        MetodoUML(
                            id="met_ins_cal",
                            nombre="registrarNota",
                            tipo_retorno="Boolean",
                            parametros=[ParametroUML(nombre="nota", tipo="Double", requerido=True)],
                            especificacion=EspecificacionMetodoUML(
                                descripcion_funcional="Registra la calificación final entre 0 y 100.",
                                tipo_operacion="business_action",
                                exposicion="user_action",
                                metodo_http="POST",
                                ruta="/api/inscripciones/{id}/registrar-nota",
                                precondiciones=["0 <= nota <= 100"],
                                postcondiciones=["Actualiza notaFinal en la inscripción"],
                                reglas_negocio=[
                                    ReglaNegocioMetodo(
                                        codigo="RANGO_NOTA",
                                        tipo="range",
                                        descripcion="La nota debe estar entre 0 y 100.",
                                        campos=["nota"],
                                        minimo=0,
                                        maximo=100,
                                        codigo_error="NOTA_FUERA_DE_RANGO",
                                    )
                                ],
                                confirmacion_requerida=True,
                                mensaje_exito="Calificación registrada correctamente",
                                estado_preparacion="listo",
                            ),
                        )
                    ],
                ),
            ],
            relaciones=[
                RelacionUML(
                    id="rel_est_cur",
                    origen_id="cls_estudiante",
                    destino_id="cls_curso",
                    tipo="asociacion",
                    etiqueta="se inscribe en",
                    multiplicidad_origen="0..*",
                    multiplicidad_destino="0..*",
                    clase_asociativa_id="cls_inscripcion",
                )
            ],
            notas=[
                NotaUML(
                    id="not_acad",
                    texto="Modelo canónico de prueba: Inscripcion actúa como clase asociativa entre Estudiante y Curso.",
                    x=560,
                    y=330,
                    conectada_a_id="cls_inscripcion",
                )
            ],
        )

    if clave_limpia == "ventas":
        return ModeloUML(
            clases=[
                ClaseUML(
                    id="cls_cliente",
                    nombre="Cliente",
                    x=70,
                    y=80,
                    atributos=[
                        AtributoUML(id="atr_cli_id", nombre="id", tipo="UUID", es_clave_primaria=True, requerido=True),
                        AtributoUML(id="atr_cli_nom", nombre="nombre", tipo="String", requerido=True),
                        AtributoUML(id="atr_cli_cor", nombre="correo", tipo="String", requerido=True),
                        AtributoUML(id="atr_cli_tel", nombre="telefono", tipo="String", requerido=False),
                    ],
                ),
                ClaseUML(
                    id="cls_pedido",
                    nombre="Pedido",
                    x=370,
                    y=80,
                    atributos=[
                        AtributoUML(id="atr_ped_id", nombre="id", tipo="UUID", es_clave_primaria=True, requerido=True),
                        AtributoUML(id="atr_ped_fec", nombre="fecha", tipo="LocalDateTime", requerido=True),
                        AtributoUML(id="atr_ped_tot", nombre="total", tipo="Double", requerido=True),
                        AtributoUML(id="atr_ped_est", nombre="estado", tipo="EstadoPedido", requerido=True),
                    ],
                    metodos=[
                        MetodoUML(
                            id="met_ped_conf",
                            nombre="confirmarPedido",
                            tipo_retorno="Boolean",
                            parametros=[ParametroUML(nombre="observacion", tipo="String", requerido=False)],
                            especificacion=EspecificacionMetodoUML(
                                descripcion_funcional="Cambia el pedido de BORRADOR a CONFIRMADO.",
                                tipo_operacion="business_action",
                                exposicion="user_action",
                                metodo_http="POST",
                                ruta="/api/pedidos/{id}/confirmar",
                                precondiciones=["El pedido tiene al menos un detalle"],
                                postcondiciones=["estado = CONFIRMADO"],
                                reglas_negocio=[
                                    ReglaNegocioMetodo(
                                        codigo="TRANSICION_CONFIRMADO",
                                        tipo="state_transition",
                                        descripcion="Solo pedidos en borrador pueden confirmarse.",
                                        campos=["estado"],
                                        codigo_error="ESTADO_INVALIDO",
                                    )
                                ],
                                confirmacion_requerida=True,
                                mensaje_exito="Pedido confirmado",
                                estado_preparacion="listo",
                            ),
                        )
                    ],
                ),
                ClaseUML(
                    id="cls_detalle",
                    nombre="DetallePedido",
                    x=370,
                    y=310,
                    atributos=[
                        AtributoUML(id="atr_det_id", nombre="id", tipo="UUID", es_clave_primaria=True, requerido=True),
                        AtributoUML(id="atr_det_can", nombre="cantidad", tipo="Integer", requerido=True),
                        AtributoUML(id="atr_det_pre", nombre="precioUnitario", tipo="Double", requerido=True),
                    ],
                ),
                ClaseUML(
                    id="cls_producto",
                    nombre="Producto",
                    x=680,
                    y=310,
                    atributos=[
                        AtributoUML(id="atr_pro_id", nombre="id", tipo="UUID", es_clave_primaria=True, requerido=True),
                        AtributoUML(id="atr_pro_nom", nombre="nombre", tipo="String", requerido=True),
                        AtributoUML(id="atr_pro_pre", nombre="precio", tipo="Double", requerido=True),
                        AtributoUML(id="atr_pro_stk", nombre="stock", tipo="Integer", requerido=True),
                    ],
                ),
                ClaseUML(
                    id="cls_estado_pedido",
                    nombre="EstadoPedido",
                    tipo_elemento="enumeracion",
                    estereotipo="enumeration",
                    x=680,
                    y=80,
                    valores_enum=["BORRADOR", "CONFIRMADO", "ENVIADO", "ANULADO"],
                ),
            ],
            relaciones=[
                RelacionUML(
                    id="rel_cli_ped",
                    origen_id="cls_cliente",
                    destino_id="cls_pedido",
                    tipo="asociacion",
                    etiqueta="realiza",
                    multiplicidad_origen="1",
                    multiplicidad_destino="0..*",
                ),
                RelacionUML(
                    id="rel_ped_det",
                    origen_id="cls_pedido",
                    destino_id="cls_detalle",
                    tipo="composicion",
                    etiqueta="contiene",
                    multiplicidad_origen="1",
                    multiplicidad_destino="1..*",
                ),
                RelacionUML(
                    id="rel_det_pro",
                    origen_id="cls_detalle",
                    destino_id="cls_producto",
                    tipo="agregacion",
                    etiqueta="incluye",
                    multiplicidad_origen="0..*",
                    multiplicidad_destino="1",
                ),
                RelacionUML(
                    id="rel_ped_est",
                    origen_id="cls_pedido",
                    destino_id="cls_estado_pedido",
                    tipo="dependencia",
                    etiqueta="usa",
                ),
            ],
        )

    if clave_limpia == "salud":
        return ModeloUML(
            clases=[
                ClaseUML(
                    id="cls_persona",
                    nombre="Persona",
                    tipo_elemento="abstracta",
                    x=300,
                    y=50,
                    atributos=[
                        AtributoUML(id="atr_per_id", nombre="id", tipo="UUID", es_clave_primaria=True, requerido=True),
                        AtributoUML(id="atr_per_ci", nombre="ci", tipo="String", requerido=True),
                        AtributoUML(id="atr_per_nom", nombre="nombreCompleto", tipo="String", requerido=True),
                    ],
                ),
                ClaseUML(
                    id="cls_paciente",
                    nombre="Paciente",
                    x=100,
                    y=260,
                    atributos=[
                        AtributoUML(id="atr_pac_seg", nombre="numeroSeguro", tipo="String", requerido=True),
                        AtributoUML(id="atr_pac_nac", nombre="fechaNacimiento", tipo="LocalDate", requerido=True),
                    ],
                ),
                ClaseUML(
                    id="cls_medico",
                    nombre="Medico",
                    x=500,
                    y=260,
                    atributos=[
                        AtributoUML(id="atr_med_mat", nombre="matricula", tipo="String", requerido=True),
                        AtributoUML(id="atr_med_esp", nombre="especialidad", tipo="String", requerido=True),
                    ],
                ),
                ClaseUML(
                    id="cls_cita",
                    nombre="CitaMedica",
                    x=300,
                    y=440,
                    atributos=[
                        AtributoUML(id="atr_cit_id", nombre="id", tipo="UUID", es_clave_primaria=True, requerido=True),
                        AtributoUML(id="atr_cit_fec", nombre="fechaHora", tipo="LocalDateTime", requerido=True),
                        AtributoUML(id="atr_cit_mot", nombre="motivo", tipo="String", requerido=True),
                        AtributoUML(id="atr_cit_est", nombre="estado", tipo="String", requerido=True),
                    ],
                    metodos=[
                        MetodoUML(
                            id="met_cit_atender",
                            nombre="marcarAtendida",
                            tipo_retorno="Boolean",
                            parametros=[ParametroUML(nombre="diagnostico", tipo="String", requerido=True)],
                            especificacion=EspecificacionMetodoUML(
                                descripcion_funcional="Registra el diagnóstico y marca la cita como ATENDIDA.",
                                tipo_operacion="business_action",
                                exposicion="user_action",
                                metodo_http="POST",
                                ruta="/api/cita-medicas/{id}/atender",
                                precondiciones=["La cita debe estar PROGRAMADA"],
                                postcondiciones=["estado = ATENDIDA"],
                                reglas_negocio=[
                                    ReglaNegocioMetodo(
                                        codigo="DIAGNOSTICO_OBLIGATORIO",
                                        tipo="length",
                                        descripcion="El diagnóstico debe tener al menos 5 caracteres.",
                                        campos=["diagnostico"],
                                        minimo=5,
                                        maximo=500,
                                        codigo_error="DIAGNOSTICO_CORTO",
                                    )
                                ],
                                mensaje_exito="Cita marcada como atendida",
                                estado_preparacion="listo",
                            ),
                        )
                    ],
                ),
            ],
            relaciones=[
                RelacionUML(id="rel_pac_per", origen_id="cls_paciente", destino_id="cls_persona", tipo="herencia"),
                RelacionUML(id="rel_med_per", origen_id="cls_medico", destino_id="cls_persona", tipo="herencia"),
                RelacionUML(
                    id="rel_pac_cit",
                    origen_id="cls_paciente",
                    destino_id="cls_cita",
                    tipo="asociacion",
                    etiqueta="solicita",
                    multiplicidad_origen="1",
                    multiplicidad_destino="0..*",
                ),
                RelacionUML(
                    id="rel_med_cit",
                    origen_id="cls_medico",
                    destino_id="cls_cita",
                    tipo="asociacion",
                    etiqueta="atiende",
                    multiplicidad_origen="1",
                    multiplicidad_destino="0..*",
                ),
            ],
        )

    return ModeloUML()
