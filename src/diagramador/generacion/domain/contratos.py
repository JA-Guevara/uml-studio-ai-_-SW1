"""Contratos puros del plan unificado de generación Backend Spring Boot + Móvil Flutter."""
from __future__ import annotations

from dataclasses import dataclass, field

from diagramador.generacion.domain.tema_flutter import TemaFlutterV2


@dataclass(frozen=True, slots=True)
class OpcionesGeneracion:
    paquete_java: str = "com.diagramador.app"
    nombre_artefacto: str = "backend-uml"
    puerto_servidor: int = 8080
    motor_bd: str = "postgresql"  # postgresql | h2
    nombre_paquete_flutter: str = "app_uml_generada"


@dataclass(frozen=True, slots=True)
class DiagnosticoPreflight:
    severidad: str  # error | advertencia | info
    codigo: str
    mensaje: str


@dataclass(frozen=True, slots=True)
class AtributoPlan:
    nombre: str
    nombre_camel: str
    nombre_snake: str
    tipo_uml: str
    tipo_java: str
    tipo_dart: str
    tipo_sqlite: str
    es_clave_primaria: bool
    es_nulo: bool
    es_enum: bool
    validaciones_java: tuple[str, ...] = ()
    ejemplo_sql: str = "'Ejemplo'"
    ejemplo_json: object = "Ejemplo"
    valor_dart_defecto: str = "''"


@dataclass(frozen=True, slots=True)
class RelacionJPAPlan:
    cardinalidad: str  # ManyToOne | OneToMany | OneToOne | ManyToMany
    tipo_uml: str
    campo_java: str
    campo_snake: str
    clase_destino: str
    tipo_pk_destino: str = "Long"
    nombre_pk_destino: str = "id"
    mapped_by: str = ""
    columna_fk: str = ""
    tabla_union: str = ""
    es_composicion: bool = False
    es_dueno_fk: bool = False


@dataclass(frozen=True, slots=True)
class MetodoPlan:
    nombre: str
    tipo_retorno_java: str
    tipo_retorno_dart: str
    parametros: tuple[tuple[str, str, str], ...] = ()  # (nombre, tipo_java, tipo_dart)
    descripcion_funcional: str = ""
    tipo_operacion: str = "business_action"
    exposicion: str = "user_action"
    metodo_http: str = "POST"
    ruta: str = ""
    precondiciones: tuple[str, ...] = ()
    postcondiciones: tuple[str, ...] = ()
    reglas_java: tuple[str, ...] = ()
    enums_reglas: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class EntidadPlan:
    id: str
    nombre: str
    nombre_snake: str
    nombre_plural: str
    ruta_api: str
    es_abstracta: bool
    es_raiz_herencia: bool
    superclase: str | None
    interfaces: tuple[str, ...]
    atributos: tuple[AtributoPlan, ...]
    relaciones: tuple[RelacionJPAPlan, ...]
    metodos: tuple[MetodoPlan, ...]
    tiene_pk_propia: bool
    tipo_pk_java: str = "Long"
    nombre_pk: str = "id"
    nombre_pk_snake: str = "id"
    seed_pk_sql: str = ""
    campos_propios_no_pk: tuple[AtributoPlan, ...] = ()
    campos_requeridos_dto: tuple[AtributoPlan, ...] = ()
    repositorios_fk: tuple[str, ...] = ()
    enums_reglas: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class EnumPlan:
    nombre: str
    valores: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class InterfazPlan:
    nombre: str
    metodos: tuple[MetodoPlan, ...]


@dataclass(frozen=True, slots=True)
class ArchivoGenerado:
    ruta: str
    contenido: str
    categoria: str  # backend | movil | docs


@dataclass(frozen=True, slots=True)
class PlanGeneracion:
    titulo: str
    slug: str
    canonical_hash: str
    opciones: OpcionesGeneracion
    tema: TemaFlutterV2
    wcag: dict
    entidades: tuple[EntidadPlan, ...]
    enumeraciones: tuple[EnumPlan, ...]
    interfaces: tuple[InterfazPlan, ...]
    diagnosticos: tuple[DiagnosticoPreflight, ...]
    tiene_errores_bloqueantes: bool
    tiene_entidad_auth: bool
    comandos_voz_es: tuple[dict, ...] = ()
    manifiesto_ui: dict = field(default_factory=dict)
