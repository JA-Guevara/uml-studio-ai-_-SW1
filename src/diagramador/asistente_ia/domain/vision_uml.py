"""Contrato de transcripción visual: datos observados primero, normalización después."""
from __future__ import annotations

import re
import unicodedata
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from diagramador.asistente_ia.domain.contratos import AccionPlanificada, ResultadoIA
from diagramador.asistente_ia.domain.errores import ImagenInvalida


class _DatoFoto(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class AtributoFoto(_DatoFoto):
    nombre: str = Field(min_length=1, max_length=80)
    tipo: str = Field(default="", max_length=80)
    visibilidad: Literal["+", "-", "#", "~"] = "-"
    es_clave_primaria: bool = False


class ParametroFoto(_DatoFoto):
    nombre: str = Field(min_length=1, max_length=80)
    tipo: str = Field(default="", max_length=80)


class MetodoFoto(_DatoFoto):
    nombre: str = Field(min_length=1, max_length=80)
    tipo_retorno: str = Field(default="", max_length=80)
    visibilidad: Literal["+", "-", "#", "~"] = "+"
    parametros: list[ParametroFoto] = Field(default_factory=list, max_length=30)


class ClaseFoto(_DatoFoto):
    nombre: str = Field(min_length=1, max_length=100)
    tipo_elemento: Literal["clase", "interfaz", "abstracta", "enumeracion"] = "clase"
    atributos: list[AtributoFoto] = Field(default_factory=list, max_length=100)
    metodos: list[MetodoFoto] = Field(default_factory=list, max_length=100)
    valores_enum: list[str] = Field(default_factory=list, max_length=100)
    pos_x: int | None = Field(default=None, ge=0, le=100)
    pos_y: int | None = Field(default=None, ge=0, le=100)


class RelacionFoto(_DatoFoto):
    origen: str = Field(min_length=1, max_length=100)
    destino: str = Field(min_length=1, max_length=100)
    tipo_relacion: Literal["asociacion", "dirigida", "agregacion", "composicion", "herencia", "realizacion", "dependencia"] = "asociacion"
    multiplicidad_origen: str = Field(default="", max_length=20)
    multiplicidad_destino: str = Field(default="", max_length=20)
    etiqueta: str = Field(default="", max_length=120)
    rol_origen: str = Field(default="", max_length=60)
    rol_destino: str = Field(default="", max_length=60)
    clase_asociativa: str = Field(default="", max_length=100)


class TranscripcionUML(_DatoFoto):
    clases: list[ClaseFoto] = Field(max_length=100)
    relaciones: list[RelacionFoto] = Field(max_length=200)
    dudas: list[str] = Field(default_factory=list, max_length=40)


def _clave(nombre: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", nombre).casefold() if c.isalnum())


def _nombre_clase_ascii(nombre: str) -> str:
    """Elimina diacríticos en nombres de clase manuscritos (Transacción -> Transaccion) para QA y generadores."""
    sin_tildes = "".join(c for c in unicodedata.normalize("NFKD", nombre) if not unicodedata.combining(c))
    limpio = re.sub(r"[^A-Za-z0-9_]+", "", sin_tildes)
    return limpio or nombre.strip()


def _tipo(nombre: str, tipo_visible: str) -> str:
    if tipo_visible:
        return {"int": "Integer", "bool": "Boolean", "decimal": "BigDecimal", "float": "Double", "date": "LocalDate", "datetime": "LocalDateTime", "void": "void"}.get(tipo_visible.lower(), tipo_visible)
    clave = _clave(nombre)
    if clave.startswith(("fecha", "fec")):
        return "LocalDate"
    if any(x in clave for x in ("monto", "precio", "saldo", "importe", "total", "sueldo")):
        return "BigDecimal"
    if clave.startswith(("cantidad", "cant", "nro", "numero")) and not clave.startswith(("numerotelefono", "nrotelefono")):
        return "Integer"
    if clave == "id":
        return "UUID"
    return "String"


def _mult(valor: str, dudas: list[str], contexto: str) -> str:
    limpio = valor.strip().upper().replace(" ", "").replace("…", "..").replace("...", "..").replace("N", "*").replace("M", "*")
    if limpio == "*":
        return "0..*"
    if limpio and not re.fullmatch(r"\d+(?:\.\.(?:\d+|\*))?", limpio):
        dudas.append(f"Multiplicidad ilegible en {contexto}: {valor}.")
        return ""
    return limpio


def convertir_transcripcion(foto: TranscripcionUML, motor: str, modelo_actual: dict) -> ResultadoIA:
    if not foto.clases:
        raise ImagenInvalida("No se reconocieron cajas UML legibles. Revisa el encuadre o vuelve a tomar la foto.")
    dudas = list(foto.dudas)
    existentes = {_clave(c["nombre"]): c["nombre"] for c in modelo_actual.get("clases", []) if c.get("nombre")}
    reconocidas: dict[str, str] = {}
    acciones = []
    inferidos = []
    for clase in foto.clases:
        clave = _clave(clase.nombre)
        if not clave or clave in reconocidas:
            dudas.append(f"Caja duplicada o ilegible: {clase.nombre}.")
            continue
        nombre = existentes.get(clave, _nombre_clase_ascii(clase.nombre))
        reconocidas[clave] = nombre
        if clave in existentes:
            dudas.append(f"{nombre} ya existe en el lienzo; no se reemplazó.")
            continue
        datos = clase.model_dump(exclude={"pos_x", "pos_y"})
        datos["nombre"] = nombre
        if clase.pos_x is not None and clase.pos_y is not None:
            datos["x"] = round(80.0 + (clase.pos_x / 100.0) * 1140.0, 1)
            datos["y"] = round(70.0 + (clase.pos_y / 100.0) * 780.0, 1)
            datos["origen_posicion"] = "foto"
        for a in datos["atributos"]:
            if not a["tipo"]:
                a["tipo"] = _tipo(a["nombre"], "")
                inferidos.append(f"{nombre}.{a['nombre']}: {a['tipo']}")
            else:
                a["tipo"] = _tipo(a["nombre"], a["tipo"])
        for metodo in datos["metodos"]:
            metodo["tipo_retorno"] = _tipo("", metodo["tipo_retorno"]) if metodo["tipo_retorno"] else "void"
            for parametro in metodo["parametros"]:
                parametro["tipo"] = _tipo(parametro["nombre"], parametro["tipo"])
        acciones.append(AccionPlanificada(tipo="crear_clase", datos=datos, explicacion=f"Crear {nombre} ({len(datos['atributos'])} atributos, {len(datos['metodos'])} métodos)"))
    total_relaciones = 0
    for relacion in foto.relaciones:
        origen = reconocidas.get(_clave(relacion.origen))
        destino = reconocidas.get(_clave(relacion.destino))
        if not origen or not destino:
            dudas.append(f"Conexión sin caja identificada: {relacion.origen} – {relacion.destino}.")
            continue
        datos = relacion.model_dump(exclude={"clase_asociativa"})
        datos.update(origen=origen, destino=destino)
        for lado in ("origen", "destino"):
            campo = f"multiplicidad_{lado}"
            datos[campo] = _mult(datos[campo], dudas, f"{origen}–{destino} ({lado})")
        if relacion.clase_asociativa:
            asociativa = reconocidas.get(_clave(relacion.clase_asociativa))
            if asociativa:
                datos["clase_asociativa"] = asociativa
            else:
                dudas.append(f"No se identificó la clase asociativa {relacion.clase_asociativa}.")
        acciones.append(AccionPlanificada(tipo="crear_relacion", datos=datos, explicacion=f"{origen} – {destino} ({datos['tipo_relacion']}, {datos['multiplicidad_origen'] or '?'} / {datos['multiplicidad_destino'] or '?'})"))
        total_relaciones += 1
    respuesta = f"Reconocí {len(reconocidas)} clases y {total_relaciones} relaciones en la imagen. Revisa la propuesta antes de usarla."
    if inferidos:
        respuesta += "\n\nTipos inferidos porque no estaban escritos: " + ", ".join(inferidos[:40]) + (" (y otros)." if len(inferidos) > 40 else ".")
    if dudas:
        respuesta += "\n\nDetalles por revisar:\n- " + "\n- ".join(dudas[:40])
    return ResultadoIA(modo="ops", respuesta=respuesta, acciones=acciones, motor=motor, intencion="vision_uml")
