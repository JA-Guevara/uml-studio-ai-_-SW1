"""Reglas puras de mapeo bidireccional UML 2.5 ↔ XMI 1.1 / XMI 2.1 (Enterprise Architect)."""
from __future__ import annotations

import json
import math
import re

VISIBILIDAD_A_XMI = {
    "+": "public",
    "-": "private",
    "#": "protected",
    "~": "package",
}

XMI_A_VISIBILIDAD = {
    "public": "+",
    "private": "-",
    "protected": "#",
    "package": "~",
}

TIPOS_XMI_A_UML = {
    "int": "Integer",
    "integer": "Integer",
    "unlimitednatural": "Integer",
    "long": "Long",
    "double": "Double",
    "float": "Double",
    "real": "Double",
    "decimal": "BigDecimal",
    "bigdecimal": "BigDecimal",
    "char": "String",
    "varchar": "String",
    "string": "String",
    "str": "String",
    "text": "String",
    "bool": "Boolean",
    "boolean": "Boolean",
    "date": "LocalDate",
    "localdate": "LocalDate",
    "datetime": "LocalDateTime",
    "timestamp": "LocalDateTime",
    "localdatetime": "LocalDateTime",
    "uuid": "UUID",
    "void": "void",
}

_PREFIJO_TIPO_EA_RE = re.compile(r"^EA(?:Java|CSharp|CPP|Python|PHP|none|VBNet|JS)_", re.IGNORECASE)


def visibilidad_a_xmi(simbolo: str) -> str:
    return VISIBILIDAD_A_XMI.get((simbolo or "+").strip(), "public")


def xmi_a_visibilidad(valor: str | None) -> str:
    limpio = (valor or "public").strip().lower()
    if limpio in VISIBILIDAD_A_XMI:
        return limpio
    return XMI_A_VISIBILIDAD.get(limpio, "+")


def normalizar_tipo_desde_xmi(tipo: str | None) -> str:
    limpio = (tipo or "").strip()
    if not limpio:
        return "String"
    if "#" in limpio:
        limpio = limpio.rsplit("#", 1)[-1].strip()
    elif "/" in limpio and (limpio.startswith("http") or limpio.startswith("pathmap:")):
        limpio = limpio.rsplit("/", 1)[-1].strip()
    limpio = _PREFIJO_TIPO_EA_RE.sub("", limpio).strip()
    if not limpio or limpio.lower() in {"uml:property", "property", "uml:attribute", "attribute"}:
        return "String"
    return TIPOS_XMI_A_UML.get(limpio.lower(), limpio)


def limpiar_rol_ea(valor: str | None) -> str:
    """Elimina prefijos de visibilidad (+ - # ~) que EA agrega a etiquetas lt/rt."""
    texto = (valor or "").strip()
    if texto and texto[0] in "+-#~":
        texto = texto[1:].strip()
    return texto


def parsear_multiplicidad_xmi21(mult: str | None) -> tuple[str, str]:
    """Descompone una multiplicidad UML ('0..*', '1', '1..*') en (lower, upper) para XMI 2.1."""
    texto = (mult or "").strip()
    if not texto:
        return "1", "1"
    if ".." in texto:
        low, up = texto.split("..", 1)
        return (low.strip() or "0"), (up.strip() or "*")
    if texto == "*":
        return "0", "*"
    return texto, texto


def formatear_multiplicidad_xmi21(lower: str | None, upper: str | None) -> str:
    """Reconstruye la multiplicidad UML desde lowerValue/upperValue de XMI 2.1."""
    low = (lower or "").strip()
    up = (upper or "").strip()
    if up == "-1":
        up = "*"
    if low == "-1":
        low = "*"
    if low and up:
        return low if low == up else f"{low}..{up}"
    return up or low


def id_xmi_seguro(identificador: str) -> str:
    limpio = re.sub(r"[^A-Za-z0-9_]", "_", str(identificador or "elem"))
    if not limpio.startswith("EAID_"):
        return f"EAID_{limpio}"
    return limpio


def parsear_geometria_ea(geometria: str | None) -> tuple[float, float, float, float] | None:
    """Interpreta `Left=200;Top=120;Right=300;Bottom=200;` de Enterprise Architect."""
    if not geometria:
        return None
    valores: dict[str, float] = {}
    for parte in geometria.split(";"):
        if "=" not in parte:
            continue
        k, v = parte.split("=", 1)
        try:
            valores[k.strip().lower()] = float(v.strip())
        except ValueError:
            continue
    if {"left", "top"} <= valores.keys() and all(math.isfinite(v) for v in valores.values()):
        left = valores["left"]
        top = valores["top"]
        right = valores.get("right", left + 230.0)
        bottom = valores.get("bottom", top + 140.0)
        # En XMI 2.1 de Enterprise Architect el eje Y suele exportarse negativo (Top=-100;Bottom=-220).
        if top < 0 and bottom < 0 and bottom < top:
            top, bottom = abs(top), abs(bottom)
        ancho = abs(right - left)
        alto = abs(bottom - top)
        return left, top, ancho or 230.0, alto or 150.0
    return None


def formatear_geometria_ea(x: float, y: float, ancho: float, alto: float) -> str:
    left = int(round(x))
    top = int(round(y))
    if not all(math.isfinite(v) for v in (x, y, ancho, alto)) or ancho <= 0 or alto <= 0:
        raise ValueError("Geometría UML inválida")
    right = int(round(x + ancho))
    bottom = int(round(y + alto))
    return f"Left={left};Top={top};Right={right};Bottom={bottom};"


def serializar_especificacion_metodo(especificacion: dict | None) -> str:
    if not especificacion:
        return ""
    if not any(
        especificacion.get(k)
        for k in ("descripcion_funcional", "ruta", "precondiciones", "postcondiciones", "reglas", "reglas_negocio")
    ):
        return ""
    return json.dumps(especificacion, ensure_ascii=False)


def deserializar_especificacion_metodo(crudo: str | None) -> dict:
    if not crudo:
        return {}
    try:
        datos = json.loads(crudo)
        return datos if isinstance(datos, dict) else {}
    except Exception:
        return {}


def clasificar_asociacion_xmi(
    *,
    agg_origen: str,
    agg_destino: str,
    nav_origen: bool,
    nav_destino: bool,
    direction_tag: str = "",
) -> tuple[str, bool]:
    """Determina el tipo UML 2.5 y si conviene invertir extremos para que el contenedor sea origen.

    Devuelve `(tipo_uml, invertir_extremos)`.
    """
    a_orig = (agg_origen or "none").strip().lower()
    a_dest = (agg_destino or "none").strip().lower()

    if a_orig == "composite":
        return "composicion", False
    if a_dest == "composite":
        return "composicion", True
    if a_orig == "shared" or a_orig == "aggregate":
        return "agregacion", False
    if a_dest == "shared" or a_dest == "aggregate":
        return "agregacion", True

    dir_low = (direction_tag or "").strip().lower()
    if dir_low == "source -> destination" or (nav_destino and not nav_origen):
        return "dirigida", False
    if dir_low == "destination -> source" or (nav_origen and not nav_destino):
        return "dirigida", True
    return "asociacion", False


def _clave_rel_fusion(rel: dict) -> tuple:
    tipo = str(rel.get("tipo") or "asociacion").strip().lower()
    orig = str(rel.get("origen_id") or "")
    dest = str(rel.get("destino_id") or "")
    if tipo in {"herencia", "realizacion", "dependencia"}:
        return (tipo, orig, dest)
    extremos = (
        (orig, str(rel.get("rol_origen") or "").strip().casefold()),
        (dest, str(rel.get("rol_destino") or "").strip().casefold()),
    )
    if tipo == "asociacion":
        extremos = tuple(sorted(extremos))
    return (tipo, extremos, rel.get("clase_asociativa_id") or None)


def fusionar_modelos_xmi(base: dict, entrante: dict) -> tuple[dict, dict]:
    """Fusiona un modelo importado desde XMI dentro de uno existente sin duplicar clases ni relaciones."""
    clases_base = [dict(c) for c in (base.get("clases") or [])]
    relaciones_base = [dict(r) for r in (base.get("relaciones") or [])]
    notas_base = [dict(n) for n in (base.get("notas") or [])]

    ids_clases = {str(c.get("id") or "") for c in clases_base}
    ids_rels = {str(r.get("id") or "") for r in relaciones_base}
    ids_notas = {str(n.get("id") or "") for n in notas_base}

    por_nombre: dict[str, dict] = {
        str(c.get("nombre") or "").strip().casefold(): c for c in clases_base
    }
    claves_rel = {_clave_rel_fusion(r) for r in relaciones_base}
    textos_notas = {str(n.get("texto") or "").strip().casefold() for n in notas_base}

    clases_ent = entrante.get("clases") or []
    desplazamiento_x = 0.0
    if clases_base and clases_ent:
        max_x_base = max(float(c.get("x") or 0) + float(c.get("ancho") or 220) for c in clases_base)
        min_x_ent = min(float(c.get("x") or 0) for c in clases_ent)
        desplazamiento_x = max(0.0, max_x_base + 80.0 - min_x_ent)

    mapa_ids: dict[str, str] = {}
    clases_nuevas = 0
    clases_actualizadas = 0

    for idx, c_in in enumerate(clases_ent, start=1):
        cid_in = str(c_in.get("id") or f"imp_{idx}")
        clave_nom = str(c_in.get("nombre") or "").strip().casefold()
        existente = por_nombre.get(clave_nom) if clave_nom else None
        if existente is not None:
            mapa_ids[cid_in] = str(existente["id"])
            cambio = False
            atrs_ex = list(existente.get("atributos") or [])
            nombres_atr = {str(a.get("nombre") or "").strip().casefold() for a in atrs_ex}
            for atr in c_in.get("atributos") or []:
                an = str(atr.get("nombre") or "").strip().casefold()
                if an and an not in nombres_atr:
                    atrs_ex.append(dict(atr))
                    nombres_atr.add(an)
                    cambio = True
            existente["atributos"] = atrs_ex

            mets_ex = list(existente.get("metodos") or [])
            nombres_met = {str(m.get("nombre") or "").strip().casefold() for m in mets_ex}
            for met in c_in.get("metodos") or []:
                mn = str(met.get("nombre") or "").strip().casefold()
                if mn and mn not in nombres_met:
                    mets_ex.append(dict(met))
                    nombres_met.add(mn)
                    cambio = True
            existente["metodos"] = mets_ex

            vals_ex = list(existente.get("valores_enum") or [])
            vals_low = {str(v).strip().casefold() for v in vals_ex}
            for v in c_in.get("valores_enum") or []:
                if str(v).strip() and str(v).strip().casefold() not in vals_low:
                    vals_ex.append(v)
                    vals_low.add(str(v).strip().casefold())
                    cambio = True
            existente["valores_enum"] = vals_ex

            if cambio:
                clases_actualizadas += 1
        else:
            copia = dict(c_in)
            nuevo_cid = cid_in
            while nuevo_cid in ids_clases:
                nuevo_cid = f"cls_imp_{idx}_{nuevo_cid}"
            copia["id"] = nuevo_cid
            copia["x"] = round(float(copia.get("x") or 80.0) + desplazamiento_x, 1)
            clases_base.append(copia)
            ids_clases.add(nuevo_cid)
            if clave_nom:
                por_nombre[clave_nom] = copia
            mapa_ids[cid_in] = nuevo_cid
            clases_nuevas += 1

    relaciones_nuevas = 0
    for idx, r_in in enumerate(entrante.get("relaciones") or [], start=1):
        orig = mapa_ids.get(str(r_in.get("origen_id") or ""))
        dest = mapa_ids.get(str(r_in.get("destino_id") or ""))
        if not orig or not dest:
            continue
        copia_r = dict(r_in)
        copia_r["origen_id"] = orig
        copia_r["destino_id"] = dest
        if copia_r.get("clase_asociativa_id"):
            copia_r["clase_asociativa_id"] = mapa_ids.get(str(copia_r["clase_asociativa_id"]))
        clave_r = _clave_rel_fusion(copia_r)
        if clave_r in claves_rel:
            continue
        rid = str(copia_r.get("id") or f"rel_imp_{idx}")
        while rid in ids_rels:
            rid = f"rel_imp_{idx}_{rid}"
        copia_r["id"] = rid
        relaciones_base.append(copia_r)
        ids_rels.add(rid)
        claves_rel.add(clave_r)
        relaciones_nuevas += 1

    notas_nuevas = 0
    for idx, n_in in enumerate(entrante.get("notas") or [], start=1):
        txt = str(n_in.get("texto") or "").strip().casefold()
        if txt and txt in textos_notas:
            continue
        copia_n = dict(n_in)
        nid = str(copia_n.get("id") or f"not_imp_{idx}")
        while nid in ids_notas:
            nid = f"not_imp_{idx}_{nid}"
        copia_n["id"] = nid
        copia_n["x"] = round(float(copia_n.get("x") or 120.0) + desplazamiento_x, 1)
        if copia_n.get("conectada_a_id"):
            copia_n["conectada_a_id"] = mapa_ids.get(str(copia_n["conectada_a_id"]))
        notas_base.append(copia_n)
        ids_notas.add(nid)
        if txt:
            textos_notas.add(txt)
        notas_nuevas += 1

    fusionado = {
        **base,
        "clases": clases_base,
        "relaciones": relaciones_base,
        "notas": notas_base,
    }
    stats = {
        "clases_nuevas": clases_nuevas,
        "clases_actualizadas": clases_actualizadas,
        "relaciones_nuevas": relaciones_nuevas,
        "notas_nuevas": notas_nuevas,
    }
    return fusionado, stats
