"""Política de seguridad y validación de acciones propuestas por la IA.

La IA propone; el backend valida cada acción contra el modelo actual y exige
confirmación humana antes de modificar el lienzo.
"""
from __future__ import annotations

import unicodedata

from diagramador.asistente_ia.domain.contratos import (
    TIPOS_ACCION_PERMITIDOS,
    AccionPlanificada,
)


MAPA_TIPOS_NORMALIZADOS = {
    "number": "Double",
    "num": "Double",
    "float": "Double",
    "decimal": "BigDecimal",
    "money": "BigDecimal",
    "currency": "BigDecimal",
    "int": "Integer",
    "bool": "Boolean",
    "str": "String",
    "text": "String",
    "varchar": "String",
    "date": "LocalDate",
    "datetime": "LocalDateTime",
    "timestamp": "LocalDateTime",
    "void": "void",
}

MAPA_RELACIONES_NORMALIZADAS = {
    "asociacion": "asociacion",
    "association": "asociacion",
    "uno a muchos": "asociacion",
    "uno_a_muchos": "asociacion",
    "muchos a muchos": "asociacion",
    "muchos_a_muchos": "asociacion",
    "uno a uno": "asociacion",
    "uno_a_uno": "asociacion",
    "1:n": "asociacion",
    "n:m": "asociacion",
    "1:1": "asociacion",
    "dirigida": "dirigida",
    "directed": "dirigida",
    "directed_association": "dirigida",
    "asociacion dirigida": "dirigida",
    "agregacion": "agregacion",
    "aggregation": "agregacion",
    "composicion": "composicion",
    "composition": "composicion",
    "herencia": "herencia",
    "inheritance": "herencia",
    "generalizacion": "herencia",
    "generalization": "herencia",
    "realizacion": "realizacion",
    "realization": "realizacion",
    "implementacion": "realizacion",
    "implementation": "realizacion",
    "dependencia": "dependencia",
    "dependency": "dependencia",
}


def _sin_tildes(valor: str | None) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", str(valor or "")) if not unicodedata.combining(c)
    )


def _normalizar_tipo_dato(valor: str | None, *, defecto: str = "String") -> str:
    limpio = str(valor or "").strip()
    if not limpio:
        return defecto
    return MAPA_TIPOS_NORMALIZADOS.get(limpio.lower(), limpio)


def _normalizar_tipo_relacion(valor: str | None) -> str:
    clave = _sin_tildes(valor).strip().lower()
    if not clave:
        return "asociacion"
    return MAPA_RELACIONES_NORMALIZADAS.get(clave, clave)


def _normalizar_multiplicidad(valor: str | None) -> str:
    limpio = str(valor or "").strip()
    if not limpio:
        return ""
    clave = limpio.lower().replace(" ", "")
    reemplazos = {
        "n": "*",
        "m": "*",
        "muchos": "0..*",
        "varios": "0..*",
        "0..n": "0..*",
        "1..n": "1..*",
        "0..m": "0..*",
        "1..m": "1..*",
        "1..1": "1",
    }
    return reemplazos.get(clave, limpio)


def _resolver_clase_existente(nombre: str | None, mapa_clases: dict[str, str], mapa_sin_tildes: dict[str, str]) -> str:
    limpio = str(nombre or "").strip()
    if not limpio:
        return ""
    if limpio.casefold() in mapa_clases:
        return mapa_clases[limpio.casefold()]
    clave_st = _sin_tildes(limpio).casefold()
    if clave_st in mapa_sin_tildes:
        return mapa_sin_tildes[clave_st]
    return limpio


def _normalizar_atributo_crudo(raw) -> dict | None:
    if isinstance(raw, dict):
        nombre = str(raw.get("nombre") or raw.get("name") or raw.get("campo") or raw.get("atributo") or "").strip()
        if not nombre:
            return None
        copia = {
            **raw,
            "nombre": nombre,
            "tipo": _normalizar_tipo_dato(raw.get("tipo") or raw.get("data_type") or raw.get("type")),
        }
        if "es_clave_primaria" not in copia:
            for alias in ("pk", "es_pk", "primary_key", "is_primary_key"):
                if alias in raw:
                    copia["es_clave_primaria"] = bool(raw[alias])
                    break
        return copia
    if isinstance(raw, str) and raw.strip():
        txt = raw.strip().lstrip("+-#~ ").strip()
        if ":" in txt:
            n, t = txt.split(":", 1)
            return {"nombre": n.strip(), "tipo": _normalizar_tipo_dato(t)}
        return {"nombre": txt.split()[0], "tipo": "String"}
    return None


def _normalizar_parametro_crudo(raw) -> dict | None:
    if isinstance(raw, dict):
        nombre = str(raw.get("nombre") or raw.get("name") or "").strip()
        if not nombre:
            return None
        return {
            "nombre": nombre,
            "tipo": _normalizar_tipo_dato(raw.get("tipo") or raw.get("data_type") or raw.get("type")),
        }
    if isinstance(raw, str) and raw.strip():
        txt = raw.strip()
        if ":" in txt:
            n, t = txt.split(":", 1)
            return {"nombre": n.strip(), "tipo": _normalizar_tipo_dato(t)}
        return {"nombre": txt.split()[0], "tipo": "String"}
    return None


def _normalizar_campos_relacion(
    datos: dict,
    mapa_clases: dict[str, str],
    mapa_sin_tildes: dict[str, str],
    ids_relaciones: set[str],
) -> None:
    if not datos.get("origen"):
        for alias in ("source", "desde", "clase_origen", "tabla_origen", "origen_nombre", "claseA"):
            if datos.get(alias):
                datos["origen"] = datos[alias]
                break
    if not datos.get("destino"):
        for alias in ("target", "hacia", "clase_destino", "tabla_destino", "destino_nombre", "claseB"):
            if datos.get(alias):
                datos["destino"] = datos[alias]
                break
    if datos.get("origen"):
        datos["origen"] = _resolver_clase_existente(datos["origen"], mapa_clases, mapa_sin_tildes)
    if datos.get("destino"):
        datos["destino"] = _resolver_clase_existente(datos["destino"], mapa_clases, mapa_sin_tildes)

    raw_tipo = datos.get("tipo_relacion") or datos.get("relationship_type") or datos.get("tipo")
    if raw_tipo:
        datos["tipo_relacion"] = _normalizar_tipo_relacion(raw_tipo)

    if not datos.get("multiplicidad_origen"):
        for alias in ("cardinalidad_origen", "source_cardinality", "multiplicidad_a"):
            if datos.get(alias):
                datos["multiplicidad_origen"] = datos[alias]
                break
    if not datos.get("multiplicidad_destino"):
        for alias in ("cardinalidad_destino", "target_cardinality", "multiplicidad_b"):
            if datos.get(alias):
                datos["multiplicidad_destino"] = datos[alias]
                break
    if datos.get("multiplicidad_origen"):
        datos["multiplicidad_origen"] = _normalizar_multiplicidad(datos["multiplicidad_origen"])
    if datos.get("multiplicidad_destino"):
        datos["multiplicidad_destino"] = _normalizar_multiplicidad(datos["multiplicidad_destino"])

    if not datos.get("etiqueta"):
        for alias in ("label", "nombre"):
            if datos.get(alias):
                datos["etiqueta"] = str(datos[alias]).strip()
                break

    rel_id = str(datos.get("relacion_id") or datos.get("id") or "").strip()
    if rel_id and ids_relaciones and rel_id not in ids_relaciones and datos.get("origen") and datos.get("destino"):
        # Si el modelo inventó un relacion_id descriptivo, se limpia para resolver por origen+destino.
        datos["relacion_id"] = ""


def filtrar_y_validar_acciones(
    acciones: list[AccionPlanificada],
    modelo_actual: dict,
    *,
    limite: int = 20,
) -> tuple[list[AccionPlanificada], list[str]]:
    """Valida y normaliza acciones propuestas por el LLM, descartando las mal formadas."""
    mapa_clases: dict[str, str] = {}
    mapa_sin_tildes: dict[str, str] = {}
    for c in modelo_actual.get("clases") or []:
        nom = (c.get("nombre") or "").strip()
        if nom:
            mapa_clases[nom.casefold()] = nom
            mapa_sin_tildes[_sin_tildes(nom).casefold()] = nom
    ids_relaciones = {
        str(r.get("id") or "").strip()
        for r in (modelo_actual.get("relaciones") or [])
        if r.get("id")
    }
    validadas: list[AccionPlanificada] = []
    advertencias: list[str] = []

    if len(acciones) > limite:
        advertencias.append(f"Se recibieron {len(acciones)} acciones; límite: {limite}.")
    for ac in acciones[:limite]:
        tipo = (ac.tipo or "").strip().lower()
        if tipo not in TIPOS_ACCION_PERMITIDOS:
            advertencias.append(f"Se descartó acción no soportada: {tipo}")
            continue
        datos = dict(ac.datos or {})
        explicacion = (ac.explicacion or "").strip()

        if tipo == "crear_clase":
            nombre = datos.get("nombre") or datos.get("className") or datos.get("clase")
            if not isinstance(nombre, str):
                continue
            nombre = nombre.strip()
            if not nombre:
                continue
            datos["nombre"] = nombre
            if datos.get("near"):
                vecina = _resolver_clase_existente(datos["near"], mapa_clases, mapa_sin_tildes)
                if vecina.casefold() in mapa_clases:
                    datos["near"] = vecina
                else:
                    datos.pop("near", None)
            if isinstance(datos.get("atributos"), list):
                datos["atributos"] = [
                    norm for a in datos["atributos"] if (norm := _normalizar_atributo_crudo(a))
                ]
            if isinstance(datos.get("metodos"), list):
                metodos_norm = []
                for m in datos["metodos"]:
                    if isinstance(m, dict) and m.get("nombre"):
                        mc = dict(m)
                        mc["tipo_retorno"] = _normalizar_tipo_dato(
                            mc.get("tipo_retorno") or mc.get("return_type"), defecto="void"
                        )
                        if isinstance(mc.get("parametros"), list):
                            mc["parametros"] = [
                                np for p in mc["parametros"] if (np := _normalizar_parametro_crudo(p))
                            ]
                        metodos_norm.append(mc)
                datos["metodos"] = metodos_norm
            if not explicacion:
                explicacion = f"Crear {datos.get('tipo_elemento', 'clase')} «{nombre}»"
            mapa_clases[nombre.casefold()] = nombre
            mapa_sin_tildes[_sin_tildes(nombre).casefold()] = nombre
        elif tipo == "renombrar_clase":
            if not datos.get("actual") and datos.get("clase"):
                datos["actual"] = datos["clase"]
            if not datos.get("nuevo") and datos.get("nuevo_nombre"):
                datos["nuevo"] = datos["nuevo_nombre"]
            if not datos.get("actual") or not datos.get("nuevo"):
                continue
            datos["actual"] = _resolver_clase_existente(datos["actual"], mapa_clases, mapa_sin_tildes)
            if not explicacion:
                explicacion = f"Renombrar «{datos['actual']}» a «{datos['nuevo']}»"
        elif tipo == "eliminar_clase":
            if not datos.get("nombre") and datos.get("clase"):
                datos["nombre"] = datos["clase"]
            if not datos.get("nombre"):
                continue
            datos["nombre"] = _resolver_clase_existente(datos["nombre"], mapa_clases, mapa_sin_tildes)
            if not explicacion:
                explicacion = f"Eliminar clase «{datos['nombre']}» y sus relaciones"
        elif tipo in {"agregar_atributo", "eliminar_atributo"}:
            if not datos.get("clase"):
                for alias in ("className", "clase_nombre", "tabla", "entidad"):
                    if datos.get(alias):
                        datos["clase"] = datos[alias]
                        break
            if not datos.get("nombre"):
                for alias in ("name", "atributo", "campo"):
                    if datos.get(alias):
                        datos["nombre"] = datos[alias]
                        break
            if not datos.get("clase") or not datos.get("nombre"):
                continue
            datos["clase"] = _resolver_clase_existente(datos["clase"], mapa_clases, mapa_sin_tildes)
            if tipo == "agregar_atributo":
                datos["tipo"] = _normalizar_tipo_dato(datos.get("tipo") or datos.get("data_type") or datos.get("type"))
                if "es_clave_primaria" not in datos:
                    for alias in ("pk", "es_pk", "primary_key", "is_primary_key"):
                        if alias in datos:
                            datos["es_clave_primaria"] = bool(datos[alias])
                            break
            if not explicacion:
                verbo = "Agregar" if tipo == "agregar_atributo" else "Eliminar"
                explicacion = f"{verbo} atributo {datos['nombre']} de «{datos['clase']}»"
        elif tipo in {"agregar_metodo", "eliminar_metodo"}:
            if not datos.get("clase"):
                for alias in ("className", "clase_nombre", "tabla", "entidad"):
                    if datos.get(alias):
                        datos["clase"] = datos[alias]
                        break
            if not datos.get("clase") or not datos.get("nombre"):
                continue
            datos["clase"] = _resolver_clase_existente(datos["clase"], mapa_clases, mapa_sin_tildes)
            if isinstance(datos.get("parametros"), list):
                datos["parametros"] = [
                    np for p in datos["parametros"] if (np := _normalizar_parametro_crudo(p))
                ]
            if not explicacion:
                verbo = "Agregar" if tipo == "agregar_metodo" else "Eliminar"
                explicacion = f"{verbo} método {datos['nombre']}() de «{datos['clase']}»"
        elif tipo == "crear_relacion":
            _normalizar_campos_relacion(datos, mapa_clases, mapa_sin_tildes, ids_relaciones)
            if not datos.get("origen") or not datos.get("destino"):
                continue
            if not explicacion:
                explicacion = (
                    f"Relacionar «{datos['origen']}» → «{datos['destino']}» ({datos.get('tipo_relacion', 'asociacion')})"
                )
        elif tipo == "actualizar_relacion":
            _normalizar_campos_relacion(datos, mapa_clases, mapa_sin_tildes, ids_relaciones)
            if not datos.get("relacion_id") and not (datos.get("origen") and datos.get("destino")):
                continue
            if not explicacion:
                et = f"«{datos.get('origen', '')}» → «{datos.get('destino', '')}»" if datos.get("origen") else datos.get("relacion_id", "")
                explicacion = f"Actualizar relación {et}"
        elif tipo == "eliminar_relacion":
            _normalizar_campos_relacion(datos, mapa_clases, mapa_sin_tildes, ids_relaciones)
            if not datos.get("relacion_id") and not (datos.get("origen") and datos.get("destino")):
                continue
            if not explicacion:
                et = f"«{datos.get('origen', '')}» → «{datos.get('destino', '')}»" if datos.get("origen") else datos.get("relacion_id", "")
                explicacion = f"Eliminar relación {et}"
        elif tipo == "agregar_nota":
            if not datos.get("texto"):
                continue
            if not explicacion:
                explicacion = "Agregar nota explicativa UML"
        elif tipo == "especificar_metodo":
            if not datos.get("clase") or not datos.get("metodo"):
                continue
            datos["clase"] = _resolver_clase_existente(datos["clase"], mapa_clases, mapa_sin_tildes)
            if not explicacion:
                explicacion = f"Definir reglas de negocio en {datos['clase']}.{datos['metodo']}()"

        validadas.append(AccionPlanificada(tipo=tipo, explicacion=explicacion, datos=datos))

    return validadas, advertencias


def depurar_atributos_redundantes(
    acciones: list[AccionPlanificada],
    modelo_actual: dict,
) -> list[AccionPlanificada]:
    """En lotes multi-acción, omite agregar_atributo ya existentes en clases reales sin afectar errores reales."""
    if len(acciones) <= 1:
        return list(acciones)
    vistos_atr: dict[str, set[str]] = {}
    for c in modelo_actual.get("clases") or []:
        nom = (c.get("nombre") or "").strip()
        if nom:
            vistos_atr[nom.casefold()] = {
                str(a.get("nombre") or "").strip().casefold()
                for a in (c.get("atributos") or [])
                if a.get("nombre")
            }
    depuradas: list[AccionPlanificada] = []
    for ac in acciones:
        if ac.tipo == "crear_clase":
            nom = str(ac.datos.get("nombre") or "").strip()
            if nom:
                vistos_atr.setdefault(
                    nom.casefold(),
                    {
                        str(a.get("nombre") or "").strip().casefold()
                        for a in (ac.datos.get("atributos") or [])
                        if isinstance(a, dict) and a.get("nombre")
                    },
                )
        elif ac.tipo == "agregar_atributo":
            cls_k = str(ac.datos.get("clase") or "").strip().casefold()
            atr_k = str(ac.datos.get("nombre") or "").strip().casefold()
            if cls_k in vistos_atr:
                if atr_k in vistos_atr[cls_k]:
                    continue
                vistos_atr[cls_k].add(atr_k)
        depuradas.append(ac)
    return depuradas or list(acciones)


def evaluar_riesgo_acciones(acciones: list[AccionPlanificada]) -> str:
    tipos = {a.tipo for a in acciones}
    if tipos & {"eliminar_clase", "eliminar_relacion", "eliminar_atributo", "eliminar_metodo"}:
        return "alto"
    if len(acciones) >= 5:
        return "medio"
    return "bajo"
