"""Exportador e importador seguro XMI 2.1 / UML 2.5 con extensión Enterprise Architect."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import NAMESPACE_URL, uuid4, uuid5

from lxml import etree

from diagramador.intercambio_xmi.domain.contratos import ResultadoImportacionXMI
from diagramador.intercambio_xmi.domain.errores import XMIMalFormado
from diagramador.intercambio_xmi.domain.mapeo_uml_xmi import (
    clasificar_asociacion_xmi,
    deserializar_especificacion_metodo,
    formatear_geometria_ea,
    formatear_multiplicidad_xmi21,
    limpiar_rol_ea,
    normalizar_tipo_desde_xmi,
    parsear_geometria_ea,
    parsear_multiplicidad_xmi21,
    serializar_especificacion_metodo,
    visibilidad_a_xmi,
    xmi_a_visibilidad,
)

NS_XMI21 = "http://schema.omg.org/spec/XMI/2.1"
NS_UML21 = "http://schema.omg.org/spec/UML/2.1"
NSMAP_21 = {"xmi": NS_XMI21, "uml": NS_UML21}

_XMI_NAMESPACES = (
    NS_XMI21,
    "http://www.omg.org/spec/XMI/20131001",
    "http://www.omg.org/spec/XMI/20110701",
    "http://schema.omg.org/spec/XMI/2.0",
)


def _local(tag: str) -> str:
    if not isinstance(tag, str):
        return ""
    return tag.split("}", 1)[1] if "}" in tag else tag


def _xmi_attr(el: etree._Element, nombre: str) -> str:
    for ns in _XMI_NAMESPACES:
        val = el.get(f"{{{ns}}}{nombre}")
        if val is not None:
            return val
    return el.get(nombre) or el.get(f"xmi.{nombre}") or ""


def _es_tipo_uml(valor: str, esperados: set[str]) -> bool:
    limpio = (valor or "").strip()
    if ":" in limpio:
        limpio = limpio.split(":", 1)[1]
    return limpio in esperados


def es_documento_xmi_2x(raiz: etree._Element) -> bool:
    """Detecta si el árbol XML corresponde a XMI 2.x / UML 2.x (incluyendo EA 15/16)."""
    version = (_xmi_attr(raiz, "version") or "").strip()
    if version.startswith("2."):
        return True
    if _local(raiz.tag) in {"Model", "Package"} and "UML" in (raiz.tag or ""):
        return True
    for el in raiz.iter():
        if _local(el.tag) == "packagedElement":
            return True
    return False


def exportar_a_xmi_21(modelo: dict, titulo: str = "Diagrama UML", *, diagrama_id: str | None = None) -> str:
    """Serializa el modelo UML 2.5 interno a XMI 2.1 con <xmi:Extension> nativa de Enterprise Architect."""
    ahora = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    espacio = uuid5(NAMESPACE_URL, f"diagramador:{diagrama_id}") if diagrama_id else uuid4()

    def eid(categoria: str, identificador: str, prefijo: str = "EAID") -> str:
        return f"{prefijo}_{str(uuid5(espacio, f'{categoria}:{identificador}')).upper().replace('-', '_')}"

    def duid(categoria: str, identificador: str) -> str:
        return uuid5(espacio, f"duid:{categoria}:{identificador}").hex[:8].upper()

    clases = modelo.get("clases") or []
    relaciones = modelo.get("relaciones") or []
    notas = modelo.get("notas") or []
    for elementos in (clases, relaciones, notas):
        ids = [str(e.get("id") or "") for e in elementos]
        if not all(ids) or len(ids) != len(set(ids)):
            raise XMIMalFormado("El modelo tiene elementos sin identificador o identificadores repetidos.")

    pkg_id = eid("paquete", "modelo", "EAPK")
    model_id = pkg_id.replace("EAPK_", "MX_EAID_", 1)
    diag_id = eid("diagrama", "clases")
    titulo_limpio = (titulo or "Diagrama UML").strip() or "Diagrama UML"

    mapa_clase_xmi = {str(c["id"]): eid("clase", str(c["id"])) for c in clases}
    mapa_clase_nombre = {str(c["id"]): str(c.get("nombre") or "Clase") for c in clases}
    mapa_clase_tipo = {str(c["id"]): (c.get("tipo_elemento") or "clase") for c in clases}
    mapa_clase_duid = {str(c["id"]): duid("clase", str(c["id"])) for c in clases}
    mapa_tipo_clase = {str(c.get("nombre") or ""): mapa_clase_xmi[str(c["id"])] for c in clases}
    mapa_relacion_xmi = {str(r["id"]): eid("relacion", str(r["id"])) for r in relaciones}
    mapa_asociativas = {
        str(r["clase_asociativa_id"]): mapa_relacion_xmi[str(r["id"])]
        for r in relaciones
        if r.get("clase_asociativa_id")
    }
    mapa_nota_xmi = {str(n["id"]): eid("nota", str(n["id"])) for n in notas}
    mapa_nota_duid = {str(n["id"]): duid("nota", str(n["id"])) for n in notas}

    # Agrupar herencias y realizaciones por clase origen para emitirlas como hijos UML 2.1
    herencias_por_origen: dict[str, list[dict]] = {}
    realizaciones_por_origen: dict[str, list[dict]] = {}
    for rel in relaciones:
        oid = str(rel.get("origen_id") or "")
        did = str(rel.get("destino_id") or "")
        if oid not in mapa_clase_xmi or did not in mapa_clase_xmi:
            raise XMIMalFormado("Hay una relación con un extremo inexistente. Corrige el modelo antes de exportar.")
        tipo_r = (rel.get("tipo") or "asociacion").lower()
        if tipo_r == "herencia":
            herencias_por_origen.setdefault(oid, []).append(rel)
        elif tipo_r == "realizacion":
            realizaciones_por_origen.setdefault(oid, []).append(rel)

    raiz = etree.Element(f"{{{NS_XMI21}}}XMI", nsmap=NSMAP_21)
    raiz.set(f"{{{NS_XMI21}}}version", "2.1")
    etree.SubElement(
        raiz,
        f"{{{NS_XMI21}}}Documentation",
        exporter="Enterprise Architect",
        exporterVersion="6.5",
    )

    uml_model = etree.SubElement(
        raiz,
        f"{{{NS_UML21}}}Model",
        {
            f"{{{NS_XMI21}}}type": "uml:Model",
            f"{{{NS_XMI21}}}id": model_id,
            "name": "EA_Model",
            "visibility": "public",
        },
    )
    pkg = etree.SubElement(
        uml_model,
        "packagedElement",
        {
            f"{{{NS_XMI21}}}type": "uml:Package",
            f"{{{NS_XMI21}}}id": pkg_id,
            "name": titulo_limpio,
            "visibility": "public",
        },
    )

    def _emitir_tipo(padre: etree._Element, nombre_tipo: str) -> None:
        t = (nombre_tipo or "String").strip()
        if t in mapa_tipo_clase:
            etree.SubElement(padre, "type", {f"{{{NS_XMI21}}}idref": mapa_tipo_clase[t]})
        else:
            etree.SubElement(
                padre,
                "type",
                {
                    f"{{{NS_XMI21}}}type": "uml:PrimitiveType",
                    "href": f"http://schema.omg.org/spec/UML/2.1/uml.xml#{t}",
                },
            )

    ea_conectores: list[dict] = []
    miembros_xmi: dict[str, dict] = {}

    # 1. Clases, Interfaces, Abstractas y Enumeraciones en UML 2.1
    for cls in clases:
        cid = str(cls["id"])
        xmi_id = mapa_clase_xmi[cid]
        tipo_el = cls.get("tipo_elemento") or "clase"
        uml_type = (
            "uml:Interface"
            if tipo_el == "interfaz"
            else ("uml:Enumeration" if tipo_el == "enumeracion" else "uml:Class")
        )
        cls_el = etree.SubElement(
            pkg,
            "packagedElement",
            {
                f"{{{NS_XMI21}}}type": uml_type,
                f"{{{NS_XMI21}}}id": xmi_id,
                "name": str(cls.get("nombre") or "Clase"),
                "visibility": "public",
                "isAbstract": "true" if tipo_el in {"abstracta", "interfaz"} else "false",
            },
        )

        for rel in herencias_por_origen.get(cid, []):
            rel_xmi = mapa_relacion_xmi[str(rel["id"])]
            dest_id = str(rel["destino_id"])
            etree.SubElement(
                cls_el,
                "generalization",
                {
                    f"{{{NS_XMI21}}}type": "uml:Generalization",
                    f"{{{NS_XMI21}}}id": rel_xmi,
                    "general": mapa_clase_xmi[dest_id],
                },
            )
            ea_conectores.append(
                {
                    "id": rel_xmi,
                    "source_id": xmi_id,
                    "target_id": mapa_clase_xmi[dest_id],
                    "source_duid": mapa_clase_duid[cid],
                    "target_duid": mapa_clase_duid[dest_id],
                    "source_name": mapa_clase_nombre[cid],
                    "target_name": mapa_clase_nombre[dest_id],
                    "source_type": "Interface" if tipo_el == "interfaz" else "Class",
                    "target_type": "Interface" if mapa_clase_tipo[dest_id] == "interfaz" else "Class",
                    "ea_type": "Generalization",
                    "link_tag": "Generalization",
                    "direction": "Source -> Destination",
                    "name": str(rel.get("etiqueta") or ""),
                    "src_mult": "",
                    "dst_mult": "",
                    "src_rol": "",
                    "dst_rol": "",
                    "src_agg": "none",
                    "dst_agg": "none",
                    "subtype": "",
                    "associationclass": "",
                    "line_style": "0",
                }
            )

        for rel in realizaciones_por_origen.get(cid, []):
            rel_xmi = mapa_relacion_xmi[str(rel["id"])]
            dest_id = str(rel["destino_id"])
            attrs_real = {
                f"{{{NS_XMI21}}}type": "uml:InterfaceRealization",
                f"{{{NS_XMI21}}}id": rel_xmi,
                "client": xmi_id,
                "supplier": mapa_clase_xmi[dest_id],
                "contract": mapa_clase_xmi[dest_id],
            }
            if rel.get("etiqueta"):
                attrs_real["name"] = str(rel["etiqueta"])
            etree.SubElement(cls_el, "interfaceRealization", attrs_real)
            ea_conectores.append(
                {
                    "id": rel_xmi,
                    "source_id": xmi_id,
                    "target_id": mapa_clase_xmi[dest_id],
                    "source_duid": mapa_clase_duid[cid],
                    "target_duid": mapa_clase_duid[dest_id],
                    "source_name": mapa_clase_nombre[cid],
                    "target_name": mapa_clase_nombre[dest_id],
                    "source_type": "Class",
                    "target_type": "Interface" if mapa_clase_tipo[dest_id] == "interfaz" else "Class",
                    "ea_type": "Realisation",
                    "link_tag": "Realisation",
                    "direction": "Source -> Destination",
                    "name": str(rel.get("etiqueta") or ""),
                    "src_mult": "",
                    "dst_mult": "",
                    "src_rol": "",
                    "dst_rol": "",
                    "src_agg": "none",
                    "dst_agg": "none",
                    "subtype": "",
                    "associationclass": "",
                    "line_style": "0",
                }
            )

        atrs_info: list[dict] = []
        ops_info: list[dict] = []
        if tipo_el == "enumeracion":
            for idx, val in enumerate(cls.get("valores_enum") or []):
                lit_id = eid("literal", f"{cid}:{idx}")
                etree.SubElement(
                    cls_el,
                    "ownedLiteral",
                    {
                        f"{{{NS_XMI21}}}type": "uml:EnumerationLiteral",
                        f"{{{NS_XMI21}}}id": lit_id,
                        "name": str(val),
                        "visibility": "public",
                    },
                )
        else:
            for idx, atr in enumerate(cls.get("atributos") or []):
                aid = eid("atributo", f"{cid}:{atr.get('id') or idx}")
                vis = visibilidad_a_xmi(atr.get("visibilidad", "-"))
                tipo_a = str(atr.get("tipo") or "String")
                prop_el = etree.SubElement(
                    cls_el,
                    "ownedAttribute",
                    {
                        f"{{{NS_XMI21}}}type": "uml:Property",
                        f"{{{NS_XMI21}}}id": aid,
                        "name": str(atr.get("nombre") or "campo"),
                        "visibility": vis,
                        "isStatic": "true" if atr.get("es_estatico") else "false",
                    },
                )
                _emitir_tipo(prop_el, tipo_a)
                if atr.get("valor_inicial") is not None:
                    etree.SubElement(
                        prop_el,
                        "defaultValue",
                        {
                            f"{{{NS_XMI21}}}type": "uml:LiteralString",
                            f"{{{NS_XMI21}}}id": eid("atr_val", f"{cid}:{idx}"),
                            "value": str(atr["valor_inicial"]),
                        },
                    )
                atrs_info.append({"xmi_id": aid, "atr": atr, "vis": vis, "tipo": tipo_a, "pos": idx})

            for idx, met in enumerate(cls.get("metodos") or []):
                mid = str(met.get("id") or idx)
                oid_xmi = eid("metodo", f"{cid}:{mid}")
                vis = visibilidad_a_xmi(met.get("visibilidad", "+"))
                retorno = str(met.get("tipo_retorno") or "void")
                op_el = etree.SubElement(
                    cls_el,
                    "ownedOperation",
                    {
                        f"{{{NS_XMI21}}}type": "uml:Operation",
                        f"{{{NS_XMI21}}}id": oid_xmi,
                        "name": str(met.get("nombre") or "operacion"),
                        "visibility": vis,
                        "isStatic": "true" if met.get("es_estatico") else "false",
                        "isAbstract": "true" if met.get("es_abstracto") else "false",
                    },
                )
                ret_p = etree.SubElement(
                    op_el,
                    "ownedParameter",
                    {
                        f"{{{NS_XMI21}}}type": "uml:Parameter",
                        f"{{{NS_XMI21}}}id": eid("retorno", f"{cid}:{mid}"),
                        "name": "return",
                        "direction": "return",
                    },
                )
                _emitir_tipo(ret_p, retorno)
                params_meta: list[dict] = []
                for p_idx, param in enumerate(met.get("parametros") or [], start=1):
                    p_tipo = str(param.get("tipo") or "String")
                    pid_xmi = eid("parametro", f"{cid}:{mid}:{p_idx}")
                    p_el = etree.SubElement(
                        op_el,
                        "ownedParameter",
                        {
                            f"{{{NS_XMI21}}}type": "uml:Parameter",
                            f"{{{NS_XMI21}}}id": pid_xmi,
                            "name": str(param.get("nombre") or f"arg{p_idx}"),
                            "direction": "in",
                        },
                    )
                    _emitir_tipo(p_el, p_tipo)
                    if param.get("valor_defecto") is not None:
                        etree.SubElement(
                            p_el,
                            "defaultValue",
                            {
                                f"{{{NS_XMI21}}}type": "uml:LiteralString",
                                f"{{{NS_XMI21}}}id": eid("param_val", f"{cid}:{mid}:{p_idx}"),
                                "value": str(param["valor_defecto"]),
                            },
                        )
                    params_meta.append({"xmi_id": pid_xmi, "param": param, "tipo": p_tipo, "pos": p_idx})
                ops_info.append(
                    {"xmi_id": oid_xmi, "met": met, "vis": vis, "retorno": retorno, "pos": idx, "params": params_meta}
                )
        miembros_xmi[cid] = {"atributos": atrs_info, "metodos": ops_info}

    # 2. Relaciones a nivel de paquete (Dependency y Associations)
    for rel in relaciones:
        rid = str(rel["id"])
        oid = str(rel["origen_id"])
        did = str(rel["destino_id"])
        rel_xmi = mapa_relacion_xmi[rid]
        tipo_r = (rel.get("tipo") or "asociacion").lower()
        if tipo_r in {"herencia", "realizacion"}:
            continue

        if tipo_r == "dependencia":
            dep_attrs = {
                f"{{{NS_XMI21}}}type": "uml:Dependency",
                f"{{{NS_XMI21}}}id": rel_xmi,
                "client": mapa_clase_xmi[oid],
                "supplier": mapa_clase_xmi[did],
            }
            if rel.get("etiqueta"):
                dep_attrs["name"] = str(rel["etiqueta"])
            etree.SubElement(pkg, "packagedElement", dep_attrs)
            ea_conectores.append(
                {
                    "id": rel_xmi,
                    "source_id": mapa_clase_xmi[oid],
                    "target_id": mapa_clase_xmi[did],
                    "source_duid": mapa_clase_duid[oid],
                    "target_duid": mapa_clase_duid[did],
                    "source_name": mapa_clase_nombre[oid],
                    "target_name": mapa_clase_nombre[did],
                    "source_type": "Class",
                    "target_type": "Class",
                    "ea_type": "Dependency",
                    "link_tag": "Dependency",
                    "direction": "Source -> Destination",
                    "name": str(rel.get("etiqueta") or ""),
                    "src_mult": "",
                    "dst_mult": "",
                    "src_rol": "",
                    "dst_rol": "",
                    "src_agg": "none",
                    "dst_agg": "none",
                    "subtype": "",
                    "associationclass": "",
                    "line_style": "0",
                }
            )
            continue

        # En EA, composición/agregación tiene source=parte (none) y target=contenedor (composite/shared)
        if tipo_r in {"composicion", "agregacion"}:
            src_cid, dst_cid = did, oid
            src_mult = str(rel.get("multiplicidad_destino") or "*")
            dst_mult = str(rel.get("multiplicidad_origen") or "1")
            src_rol = str(rel.get("rol_destino") or "")
            dst_rol = str(rel.get("rol_origen") or "")
            src_agg = "none"
            dst_agg = "composite" if tipo_r == "composicion" else "shared"
            ea_type = "Aggregation"
            subtype = "Strong" if tipo_r == "composicion" else "Weak"
            direction = "Source -> Destination"
            src_nav, dst_nav = "false", "true"
        else:
            src_cid, dst_cid = oid, did
            src_mult = str(rel.get("multiplicidad_origen") or "1")
            dst_mult = str(rel.get("multiplicidad_destino") or "*")
            src_rol = str(rel.get("rol_origen") or "")
            dst_rol = str(rel.get("rol_destino") or "")
            src_agg, dst_agg = "none", "none"
            ea_type = "Association"
            asoc_cls_id = mapa_clase_xmi.get(str(rel.get("clase_asociativa_id") or ""), "")
            subtype = "Class" if asoc_cls_id else ""
            direction = "Source -> Destination" if tipo_r == "dirigida" else "Unspecified"
            src_nav = "false" if tipo_r == "dirigida" else "true"
            dst_nav = "true"

        asoc_cls_xmi = mapa_clase_xmi.get(str(rel.get("clase_asociativa_id") or ""), "")
        assoc_attrs = {
            f"{{{NS_XMI21}}}type": "uml:Association",
            f"{{{NS_XMI21}}}id": rel_xmi,
            "visibility": "public",
        }
        if rel.get("etiqueta"):
            assoc_attrs["name"] = str(rel["etiqueta"])
        assoc_el = etree.SubElement(pkg, "packagedElement", assoc_attrs)
        end_src_id = eid("end_src", rid)
        end_dst_id = eid("end_dst", rid)
        etree.SubElement(assoc_el, "memberEnd", {f"{{{NS_XMI21}}}idref": end_src_id})
        etree.SubElement(assoc_el, "memberEnd", {f"{{{NS_XMI21}}}idref": end_dst_id})

        for end_id, cid_ref, rol, mult, agg, nav in (
            (end_src_id, src_cid, src_rol, src_mult, src_agg, src_nav),
            (end_dst_id, dst_cid, dst_rol, dst_mult, dst_agg, dst_nav),
        ):
            e_attrs = {
                f"{{{NS_XMI21}}}type": "uml:Property",
                f"{{{NS_XMI21}}}id": end_id,
                "visibility": "public",
                "aggregation": agg,
                "isNavigable": nav,
                "association": rel_xmi,
            }
            if rol:
                e_attrs["name"] = rol
            end_el = etree.SubElement(assoc_el, "ownedEnd", e_attrs)
            etree.SubElement(end_el, "type", {f"{{{NS_XMI21}}}idref": mapa_clase_xmi[cid_ref]})
            if mult:
                low, up = parsear_multiplicidad_xmi21(mult)
                etree.SubElement(
                    end_el,
                    "lowerValue",
                    {
                        f"{{{NS_XMI21}}}type": "uml:LiteralInteger",
                        f"{{{NS_XMI21}}}id": f"{end_id}_LOW",
                        "value": low,
                    },
                )
                etree.SubElement(
                    end_el,
                    "upperValue",
                    {
                        f"{{{NS_XMI21}}}type": "uml:LiteralUnlimitedNatural",
                        f"{{{NS_XMI21}}}id": f"{end_id}_UP",
                        "value": up,
                    },
                )

        ea_conectores.append(
            {
                "id": rel_xmi,
                "source_id": mapa_clase_xmi[src_cid],
                "target_id": mapa_clase_xmi[dst_cid],
                "source_duid": mapa_clase_duid[src_cid],
                "target_duid": mapa_clase_duid[dst_cid],
                "source_name": mapa_clase_nombre[src_cid],
                "target_name": mapa_clase_nombre[dst_cid],
                "source_type": "Interface" if mapa_clase_tipo[src_cid] == "interfaz" else "Class",
                "target_type": "Interface" if mapa_clase_tipo[dst_cid] == "interfaz" else "Class",
                "ea_type": ea_type,
                "link_tag": ea_type,
                "direction": direction,
                "name": str(rel.get("etiqueta") or ""),
                "src_mult": src_mult,
                "dst_mult": dst_mult,
                "src_rol": src_rol,
                "dst_rol": dst_rol,
                "src_agg": src_agg,
                "dst_agg": dst_agg,
                "subtype": subtype,
                "associationclass": asoc_cls_xmi,
                "line_style": "0",
            }
        )

    # 3. Notas UML (ownedComment) + NoteLink
    for nota in notas:
        nid = str(nota["id"])
        nxmi = mapa_nota_xmi[nid]
        texto = str(nota.get("texto") or "")
        conectada_cid = str(nota.get("conectada_a_id") or "")
        conectada_xmi = mapa_clase_xmi.get(conectada_cid, "")
        c_attrs = {f"{{{NS_XMI21}}}type": "uml:Comment", f"{{{NS_XMI21}}}id": nxmi, "body": texto}
        if conectada_xmi:
            c_attrs["annotatedElement"] = conectada_xmi
        com = etree.SubElement(pkg, "ownedComment", c_attrs)
        etree.SubElement(com, "body").text = texto
        if conectada_xmi:
            nl_id = eid("notelink", nid)
            ea_conectores.append(
                {
                    "id": nl_id,
                    "source_id": nxmi,
                    "target_id": conectada_xmi,
                    "source_duid": mapa_nota_duid[nid],
                    "target_duid": mapa_clase_duid[conectada_cid],
                    "source_name": "Nota",
                    "target_name": mapa_clase_nombre[conectada_cid],
                    "source_type": "Note",
                    "target_type": "Class",
                    "ea_type": "NoteLink",
                    "link_tag": "NoteLink",
                    "direction": "Unspecified",
                    "name": "",
                    "src_mult": "",
                    "dst_mult": "",
                    "src_rol": "",
                    "dst_rol": "",
                    "src_agg": "none",
                    "dst_agg": "none",
                    "subtype": "",
                    "associationclass": "",
                    "line_style": "1",
                }
            )

    # 4. Extensión nativa Enterprise Architect (<xmi:Extension>)
    ext = etree.SubElement(
        raiz,
        f"{{{NS_XMI21}}}Extension",
        extender="Enterprise Architect",
        extenderID="6.5",
    )
    elements_el = etree.SubElement(ext, "elements")
    pkg_ext = etree.SubElement(
        elements_el,
        "element",
        {
            f"{{{NS_XMI21}}}idref": pkg_id,
            f"{{{NS_XMI21}}}type": "uml:Package",
            "name": titulo_limpio,
            "scope": "public",
        },
    )
    etree.SubElement(pkg_ext, "properties", isSpecification="false", sType="Package", ntype="0", scope="public")

    for cls in clases:
        cid = str(cls["id"])
        xmi_id = mapa_clase_xmi[cid]
        tipo_el = cls.get("tipo_elemento") or "clase"
        s_type = "Interface" if tipo_el == "interfaz" else ("Enumeration" if tipo_el == "enumeracion" else "Class")
        uml_type = f"uml:{s_type}"
        el_ext = etree.SubElement(
            elements_el,
            "element",
            {
                f"{{{NS_XMI21}}}idref": xmi_id,
                f"{{{NS_XMI21}}}type": uml_type,
                "name": str(cls.get("nombre") or "Clase"),
                "scope": "public",
            },
        )
        props_attrs = {
            "isSpecification": "false",
            "sType": s_type,
            "ntype": "17" if cid in mapa_asociativas else "0",
            "scope": "public",
            "isAbstract": "true" if tipo_el in {"abstracta", "interfaz"} else "false",
        }
        estereotipo = (cls.get("estereotipo") or "").strip()
        if tipo_el == "enumeracion" and not estereotipo:
            estereotipo = "enumeration"
        if estereotipo:
            props_attrs["stereotype"] = estereotipo
        if cls.get("descripcion"):
            props_attrs["documentation"] = str(cls["descripcion"])
        etree.SubElement(el_ext, "properties", props_attrs)
        etree.SubElement(el_ext, "model", package=pkg_id)

        tags_el = etree.SubElement(el_ext, "tags")
        etree.SubElement(
            tags_el,
            "tag",
            {f"{{{NS_XMI21}}}id": eid("tag_tipo", cid), "name": "diagramador_tipo_elemento", "value": tipo_el},
        )
        if cid in mapa_asociativas:
            etree.SubElement(
                tags_el,
                "tag",
                {f"{{{NS_XMI21}}}id": eid("tag_conid", cid), "name": "conID", "value": mapa_asociativas[cid]},
            )

        info_m = miembros_xmi[cid]
        if info_m["atributos"]:
            atrs_ext = etree.SubElement(el_ext, "attributes")
            for item in info_m["atributos"]:
                atr = item["atr"]
                a_ext = etree.SubElement(
                    atrs_ext,
                    "attribute",
                    {
                        f"{{{NS_XMI21}}}idref": item["xmi_id"],
                        "name": str(atr.get("nombre") or "campo"),
                        "scope": item["vis"].capitalize(),
                    },
                )
                etree.SubElement(a_ext, "properties", type=item["tipo"], derived="0", collection="false")
                etree.SubElement(
                    a_ext,
                    "modifiers",
                    isStatic="true" if atr.get("es_estatico") else "false",
                    isConst="false",
                )
                a_tags = etree.SubElement(a_ext, "tags")
                etree.SubElement(a_tags, "tag", name="pk", value="true" if atr.get("es_clave_primaria") else "false")
                etree.SubElement(a_tags, "tag", name="nullable", value="false" if atr.get("requerido") else "true")
                if atr.get("multiplicidad"):
                    etree.SubElement(a_tags, "tag", name="diagramador_multiplicidad", value=str(atr["multiplicidad"]))

        if info_m["metodos"]:
            ops_ext = etree.SubElement(el_ext, "operations")
            for item in info_m["metodos"]:
                met = item["met"]
                o_ext = etree.SubElement(
                    ops_ext,
                    "operation",
                    {
                        f"{{{NS_XMI21}}}idref": item["xmi_id"],
                        "name": str(met.get("nombre") or "operacion"),
                        "scope": item["vis"].capitalize(),
                    },
                )
                etree.SubElement(
                    o_ext,
                    "properties",
                    returnType=item["retorno"],
                    isAbstract="true" if met.get("es_abstracto") else "false",
                )
                etree.SubElement(
                    o_ext,
                    "modifiers",
                    isStatic="true" if met.get("es_estatico") else "false",
                    isConst="false",
                )
                spec_json = serializar_especificacion_metodo(met.get("especificacion"))
                if spec_json or item["params"]:
                    o_tags = etree.SubElement(o_ext, "tags")
                    if spec_json:
                        etree.SubElement(o_tags, "tag", name="diagramador_especificacion", value=spec_json)
                    for p_it in item["params"]:
                        p = p_it["param"]
                        if not p.get("requerido", True):
                            etree.SubElement(o_tags, "tag", name=f"param_req:{p.get('nombre')}", value="false")
                        if p.get("valor_defecto") is not None:
                            etree.SubElement(
                                o_tags, "tag", name=f"param_def:{p.get('nombre')}", value=str(p["valor_defecto"])
                            )

        links_cls = [c for c in ea_conectores if c["source_id"] == xmi_id or c["target_id"] == xmi_id]
        if links_cls:
            links_el = etree.SubElement(el_ext, "links")
            for lk in links_cls:
                etree.SubElement(
                    links_el,
                    lk["link_tag"],
                    {f"{{{NS_XMI21}}}id": lk["id"], "start": lk["source_id"], "end": lk["target_id"]},
                )

    for nota in notas:
        nid = str(nota["id"])
        nxmi = mapa_nota_xmi[nid]
        texto = str(nota.get("texto") or "")
        n_ext = etree.SubElement(
            elements_el,
            "element",
            {f"{{{NS_XMI21}}}idref": nxmi, f"{{{NS_XMI21}}}type": "uml:Note", "name": "Note", "scope": "public"},
        )
        etree.SubElement(
            n_ext,
            "properties",
            isSpecification="false",
            sType="Note",
            ntype="0",
            scope="public",
            documentation=texto,
        )
        etree.SubElement(n_ext, "model", package=pkg_id)

    connectors_el = etree.SubElement(ext, "connectors")
    for conn in ea_conectores:
        c_el = etree.SubElement(connectors_el, "connector", {f"{{{NS_XMI21}}}idref": conn["id"]})
        src_el = etree.SubElement(c_el, "source", {f"{{{NS_XMI21}}}idref": conn["source_id"]})
        etree.SubElement(src_el, "model", type=conn["source_type"], name=conn["source_name"])
        src_role = {"visibility": "Public", "targetScope": "instance"}
        if conn["src_rol"]:
            src_role["name"] = conn["src_rol"]
        etree.SubElement(src_el, "role", src_role)
        etree.SubElement(src_el, "type", multiplicity=conn["src_mult"], aggregation=conn["src_agg"])

        dst_el = etree.SubElement(c_el, "target", {f"{{{NS_XMI21}}}idref": conn["target_id"]})
        etree.SubElement(dst_el, "model", type=conn["target_type"], name=conn["target_name"])
        dst_role = {"visibility": "Public", "targetScope": "instance"}
        if conn["dst_rol"]:
            dst_role["name"] = conn["dst_rol"]
        etree.SubElement(dst_el, "role", dst_role)
        etree.SubElement(dst_el, "type", multiplicity=conn["dst_mult"], aggregation=conn["dst_agg"])

        c_props = {"ea_type": conn["ea_type"], "direction": conn["direction"]}
        if conn["subtype"]:
            c_props["subtype"] = conn["subtype"]
        etree.SubElement(c_el, "properties", c_props)
        labels_attrs = {}
        if conn["src_mult"]:
            labels_attrs["lb"] = conn["src_mult"]
        if conn["dst_mult"]:
            labels_attrs["rb"] = conn["dst_mult"]
        if conn["src_rol"]:
            labels_attrs["lt"] = f"+{conn['src_rol']}"
        if conn["dst_rol"]:
            labels_attrs["rt"] = f"+{conn['dst_rol']}"
        if conn["name"]:
            labels_attrs["mt"] = conn["name"]
        if labels_attrs:
            etree.SubElement(c_el, "labels", labels_attrs)
        if conn["associationclass"]:
            etree.SubElement(c_el, "extendedProperties", associationclass=conn["associationclass"])
        etree.SubElement(
            c_el,
            "appearance",
            linemode="3",
            linecolor="-1",
            linewidth="0",
            seqno="0",
            headStyle="0",
            lineStyle=conn["line_style"],
        )

    diagrams_el = etree.SubElement(ext, "diagrams")
    diag_el = etree.SubElement(diagrams_el, "diagram", {f"{{{NS_XMI21}}}id": diag_id})
    etree.SubElement(diag_el, "model", package=pkg_id, localID="1", owner=pkg_id)
    etree.SubElement(diag_el, "properties", name=titulo_limpio, type="Logical")
    etree.SubElement(diag_el, "project", author="Diagramador UML", version="1.0", created=ahora, modified=ahora)
    etree.SubElement(
        diag_el,
        "style1",
        value="ShowPrivate=1;ShowProtected=1;ShowPublic=1;HideRelationships=0;HideAtts=0;HideOps=0;OpParams=1;ShowOpRetType=1;",
    )
    diag_elems = etree.SubElement(diag_el, "elements")
    seq = 1
    for cls in clases:
        cid = str(cls["id"])
        etree.SubElement(
            diag_elems,
            "element",
            geometry=formatear_geometria_ea(
                float(cls.get("x", 80)),
                float(cls.get("y", 80)),
                float(cls.get("ancho", 230)),
                float(cls.get("alto", 150)),
            ),
            subject=mapa_clase_xmi[cid],
            seqno=str(seq),
            style=f"DUID={mapa_clase_duid[cid]};",
        )
        seq += 1
    for nota in notas:
        nid = str(nota["id"])
        etree.SubElement(
            diag_elems,
            "element",
            geometry=formatear_geometria_ea(
                float(nota.get("x", 80)),
                float(nota.get("y", 360)),
                float(nota.get("ancho", 210)),
                float(nota.get("alto", 90)),
            ),
            subject=mapa_nota_xmi[nid],
            seqno=str(seq),
            style=f"DUID={mapa_nota_duid[nid]};",
        )
        seq += 1
    for conn in ea_conectores:
        etree.SubElement(
            diag_elems,
            "element",
            geometry="SX=0;SY=0;EX=0;EY=0;EDGE=2;$LLB=;LLT=;LMT=;LMB=;LRT=;LRB=;IRHS=;ILHS=;Path=;",
            subject=conn["id"],
            style=f"Mode=3;EOID={conn['target_duid']};SOID={conn['source_duid']};Color=-1;LWidth=0;Hidden=0;",
        )

    return etree.tostring(raiz, pretty_print=True, xml_declaration=True, encoding="UTF-8").decode("utf-8")


def _resolver_tipo_xmi21(el: etree._Element, nombres_por_id: dict[str, str], fallback: str = "") -> str:
    tipo_directo = el.get("type") or ""
    if tipo_directo:
        if tipo_directo in nombres_por_id:
            return nombres_por_id[tipo_directo]
        return normalizar_tipo_desde_xmi(tipo_directo)
    for hijo in el:
        if _local(hijo.tag) == "type":
            idref = _xmi_attr(hijo, "idref")
            if idref and idref in nombres_por_id:
                return nombres_por_id[idref]
            bruto = hijo.get("name") or hijo.get("href") or idref or ""
            if bruto:
                return normalizar_tipo_desde_xmi(bruto)
    if fallback:
        return normalizar_tipo_desde_xmi(fallback)
    return "String"


def _extraer_mult_extremo(end_el: etree._Element) -> str:
    low, up = "", ""
    for hijo in end_el:
        loc = _local(hijo.tag)
        if loc == "lowerValue":
            low = hijo.get("value") or ""
        elif loc == "upperValue":
            up = hijo.get("value") or ""
    return formatear_multiplicidad_xmi21(low, up)


def importar_xmi_2x(raiz: etree._Element, nombre_archivo: str = "modelo.xmi") -> ResultadoImportacionXMI:
    """Importa archivos XMI 2.1 / 2.4.1 / UML 2.5 (incluyendo <xmi:Extension> de Enterprise Architect)."""
    # 1. Indexar nombres de tipos, propiedades (para memberEnd) y metadatos de <xmi:Extension>
    nombres_por_id: dict[str, str] = {}
    propiedades_por_id: dict[str, tuple[etree._Element, str]] = {}
    geometrias: dict[str, tuple[float, float, float, float]] = {}
    ea_elementos: dict[str, dict] = {}
    ea_atributos: dict[str, dict] = {}
    ea_operaciones: dict[str, dict] = {}
    ea_conectores: dict[str, dict] = {}
    titulo_diagrama = ""

    for el in raiz.iter():
        loc = _local(el.tag)
        xid = _xmi_attr(el, "id")
        xtype = _xmi_attr(el, "type")
        if loc == "packagedElement":
            if _es_tipo_uml(xtype, {"Package"}) and el.get("name") and not titulo_diagrama:
                titulo_diagrama = el.get("name").strip()
            elif _es_tipo_uml(xtype, {"Class", "Interface", "Enumeration", "AssociationClass", "DataType", "PrimitiveType"}):
                if xid and el.get("name"):
                    nombres_por_id[xid] = el.get("name").strip()
        elif loc in {"ownedAttribute", "ownedEnd"} and xid:
            padre = el.getparent()
            padre_id = _xmi_attr(padre, "id") if padre is not None else ""
            propiedades_por_id[xid] = (el, padre_id)

    # Leer <xmi:Extension> (geometría, propiedades EA, tags, atributos, operaciones y conectores)
    for ext in raiz.iter():
        if _local(ext.tag) != "Extension":
            continue
        for sub in ext.iter():
            sloc = _local(sub.tag)
            if sloc == "diagram":
                for p in sub:
                    if _local(p.tag) == "properties" and p.get("name") and not titulo_diagrama:
                        titulo_diagrama = p.get("name").strip()
            elif sloc == "element" and sub.get("geometry") and sub.get("subject"):
                geom = parsear_geometria_ea(sub.get("geometry"))
                if geom:
                    geometrias[sub.get("subject")] = geom
            elif sloc == "element" and _xmi_attr(sub, "idref"):
                ref = _xmi_attr(sub, "idref")
                meta = ea_elementos.setdefault(ref, {"tags": {}})
                meta["xmi_type"] = _xmi_attr(sub, "type")
                if sub.get("name"):
                    meta["name"] = sub.get("name")
                for h in sub:
                    hloc = _local(h.tag)
                    if hloc == "properties":
                        for k in ("sType", "ntype", "stereotype", "documentation", "isAbstract"):
                            if h.get(k) is not None:
                                meta[k] = h.get(k)
                    elif hloc == "documentation" and h.get("value"):
                        meta["documentation"] = h.get("value")
                    elif hloc == "extendedProperties" and h.get("documentation"):
                        meta["documentation"] = h.get("documentation")
                    elif hloc == "tags":
                        for tg in h:
                            if _local(tg.tag) == "tag" and tg.get("name"):
                                meta["tags"][tg.get("name")] = tg.get("value") or ""
                    elif hloc == "attributes":
                        for ael in h:
                            aref = _xmi_attr(ael, "idref")
                            if not aref:
                                continue
                            am = ea_atributos.setdefault(aref, {"tags": {}})
                            for ah in ael:
                                ahloc = _local(ah.tag)
                                if ahloc == "properties" and ah.get("type"):
                                    am["type"] = ah.get("type")
                                elif ahloc == "model" and ah.get("type") and not am.get("type"):
                                    am["type"] = ah.get("type")
                                elif ahloc == "modifiers" and ah.get("isStatic"):
                                    am["isStatic"] = ah.get("isStatic")
                                elif ahloc == "tags":
                                    for tg in ah:
                                        if _local(tg.tag) == "tag" and tg.get("name"):
                                            am["tags"][tg.get("name")] = tg.get("value") or ""
                    elif hloc == "operations":
                        for oel in h:
                            oref = _xmi_attr(oel, "idref")
                            if not oref:
                                continue
                            om = ea_operaciones.setdefault(oref, {"tags": {}})
                            for oh in oel:
                                ohloc = _local(oh.tag)
                                if ohloc == "properties":
                                    if oh.get("returnType"):
                                        om["returnType"] = oh.get("returnType")
                                    if oh.get("isAbstract"):
                                        om["isAbstract"] = oh.get("isAbstract")
                                elif ohloc == "modifiers" and oh.get("isStatic"):
                                    om["isStatic"] = oh.get("isStatic")
                                elif ohloc == "tags":
                                    for tg in oh:
                                        if _local(tg.tag) == "tag" and tg.get("name"):
                                            om["tags"][tg.get("name")] = tg.get("value") or ""
            elif sloc == "connector" and _xmi_attr(sub, "idref"):
                cref = _xmi_attr(sub, "idref")
                cm: dict = {"id": cref, "name": sub.get("name") or ""}
                for h in sub:
                    hloc = _local(h.tag)
                    if hloc in {"source", "target"}:
                        cm[f"{hloc}_id"] = _xmi_attr(h, "idref")
                        for sh in h:
                            shloc = _local(sh.tag)
                            if shloc == "type":
                                cm[f"{hloc}_mult"] = sh.get("multiplicity") or ""
                                cm[f"{hloc}_agg"] = sh.get("aggregation") or "none"
                            elif shloc == "role":
                                cm[f"{hloc}_rol"] = sh.get("name") or ""
                            elif shloc == "modifiers" and sh.get("isNavigable") is not None:
                                cm[f"{hloc}_nav"] = sh.get("isNavigable")
                    elif hloc == "properties":
                        cm["ea_type"] = h.get("ea_type") or ""
                        cm["direction"] = h.get("direction") or ""
                        cm["subtype"] = h.get("subtype") or ""
                    elif hloc == "labels":
                        cm["lb"] = h.get("lb") or ""
                        cm["rb"] = h.get("rb") or ""
                        cm["lt"] = h.get("lt") or ""
                        cm["rt"] = h.get("rt") or ""
                        cm["mt"] = h.get("mt") or ""
                    elif hloc == "extendedProperties" and h.get("associationclass"):
                        cm["associationclass"] = h.get("associationclass")
                ea_conectores[cref] = cm

    clases: list[dict] = []
    relaciones: list[dict] = []
    notas: list[dict] = []
    advertencias: list[str] = []
    xmi_a_clase_id: dict[str, str] = {}
    xmi_a_nota_id: dict[str, int] = {}
    asociaciones_por_clase: dict[str, str] = {}
    herencias_pendientes: list[tuple[str, str, str]] = []
    realizaciones_pendientes: list[tuple[str, str, str]] = []
    indice_pos = 0

    # 2. Clases, Interfaces, Enumeraciones y AssociationClass
    for el in raiz.iter():
        if _local(el.tag) != "packagedElement":
            continue
        xtype = _xmi_attr(el, "type")
        if not _es_tipo_uml(xtype, {"Class", "Interface", "Enumeration", "AssociationClass"}):
            continue
        nombre = (el.get("name") or "").strip()
        if not nombre or nombre == "EARootClass":
            continue
        xid = _xmi_attr(el, "id") or f"cls21_{indice_pos}"
        if xid in xmi_a_clase_id:
            continue

        meta = ea_elementos.get(xid, {})
        tags = meta.get("tags") or {}
        s_type = (meta.get("sType") or "").lower()
        stereotipo = (meta.get("stereotype") or "").strip()
        tipo_tag = (tags.get("diagramador_tipo_elemento") or "").lower()

        if tipo_tag in {"clase", "interfaz", "abstracta", "enumeracion"}:
            tipo_elemento = tipo_tag
        elif _es_tipo_uml(xtype, {"Interface"}) or s_type == "interface" or stereotipo.lower() == "interface":
            tipo_elemento = "interfaz"
        elif _es_tipo_uml(xtype, {"Enumeration"}) or s_type == "enumeration" or stereotipo.lower() in {"enumeration", "enum"}:
            tipo_elemento = "enumeracion"
        elif (el.get("isAbstract") or meta.get("isAbstract") or "").lower() == "true":
            tipo_elemento = "abstracta"
        else:
            tipo_elemento = "clase"

        clase_id = f"cls_{indice_pos + 1}"
        xmi_a_clase_id[xid] = clase_id
        if tags.get("conID"):
            asociaciones_por_clase[tags["conID"]] = clase_id

        if xid in geometrias:
            gx, gy, gw, gh = geometrias[xid]
        else:
            gx = 60.0 + (indice_pos % 3) * 290.0
            gy = 60.0 + (indice_pos // 3) * 230.0
            gw, gh = 230.0, 150.0
        indice_pos += 1

        atributos: list[dict] = []
        metodos: list[dict] = []
        valores_enum: list[str] = []

        for hijo in el:
            hloc = _local(hijo.tag)
            if hloc == "ownedLiteral":
                lname = (hijo.get("name") or "").strip()
                if lname:
                    valores_enum.append(lname)
            elif hloc == "ownedAttribute":
                # Saltar extremos de asociación embebidos como ownedAttribute en la clase
                if hijo.get("association"):
                    continue
                aname = (hijo.get("name") or "").strip()
                if not aname:
                    continue
                if tipo_elemento == "enumeracion":
                    valores_enum.append(aname)
                    continue
                aid = _xmi_attr(hijo, "id")
                am = ea_atributos.get(aid, {})
                atags = am.get("tags") or {}
                tipo_a = _resolver_tipo_xmi21(hijo, nombres_por_id, fallback=am.get("type") or "")
                val_ini = None
                for sub in hijo:
                    if _local(sub.tag) == "defaultValue" and sub.get("value") is not None:
                        val_ini = sub.get("value")
                atributos.append(
                    {
                        "id": f"atr_{clase_id}_{len(atributos) + 1}",
                        "nombre": aname,
                        "tipo": tipo_a,
                        "visibilidad": xmi_a_visibilidad(hijo.get("visibility")),
                        "es_estatico": (hijo.get("isStatic") or am.get("isStatic") or "").lower() == "true",
                        "es_clave_primaria": (atags.get("pk") or "").lower() == "true",
                        "requerido": (atags.get("nullable") or "true").lower() == "false",
                        "valor_inicial": val_ini,
                        "multiplicidad": atags.get("diagramador_multiplicidad"),
                    }
                )
            elif hloc == "ownedOperation":
                mname = (hijo.get("name") or "").strip()
                if not mname:
                    continue
                oid = _xmi_attr(hijo, "id")
                om = ea_operaciones.get(oid, {})
                otags = om.get("tags") or {}
                retorno = om.get("returnType") or "void"
                parametros: list[dict] = []
                for p in hijo:
                    if _local(p.tag) != "ownedParameter":
                        continue
                    direction = (p.get("direction") or "in").lower()
                    ptipo = _resolver_tipo_xmi21(p, nombres_por_id)
                    if direction == "return":
                        retorno = ptipo
                    else:
                        pname = (p.get("name") or "").strip()
                        if pname:
                            p_def = otags.get(f"param_def:{pname}")
                            if p_def is None:
                                for ps in p:
                                    if _local(ps.tag) == "defaultValue" and ps.get("value") is not None:
                                        p_def = ps.get("value")
                            parametros.append(
                                {
                                    "nombre": pname,
                                    "tipo": ptipo,
                                    "requerido": otags.get(f"param_req:{pname}", "true").lower() == "true",
                                    "valor_defecto": p_def,
                                }
                            )
                metodos.append(
                    {
                        "id": f"met_{clase_id}_{len(metodos) + 1}",
                        "nombre": mname,
                        "visibilidad": xmi_a_visibilidad(hijo.get("visibility")),
                        "tipo_retorno": normalizar_tipo_desde_xmi(retorno),
                        "parametros": parametros,
                        "es_estatico": (hijo.get("isStatic") or om.get("isStatic") or "").lower() == "true",
                        "es_abstracto": (hijo.get("isAbstract") or om.get("isAbstract") or "").lower() == "true",
                        "especificacion": deserializar_especificacion_metodo(otags.get("diagramador_especificacion")),
                    }
                )
            elif hloc == "generalization":
                sup = hijo.get("general") or ""
                if sup:
                    herencias_pendientes.append((clase_id, sup, _xmi_attr(hijo, "id")))
            elif hloc == "interfaceRealization":
                sup = hijo.get("contract") or hijo.get("supplier") or ""
                if sup:
                    realizaciones_pendientes.append((clase_id, sup, hijo.get("name") or ""))

        if tipo_elemento in {"clase", "abstracta"} and atributos and not any(a["es_clave_primaria"] for a in atributos):
            for a in atributos:
                if a["nombre"].lower() == "id":
                    a["es_clave_primaria"] = True
                    break

        clases.append(
            {
                "id": clase_id,
                "nombre": nombre,
                "tipo_elemento": tipo_elemento,
                "estereotipo": "" if stereotipo.lower() == "enumeration" and tipo_elemento == "enumeracion" else stereotipo,
                "descripcion": meta.get("documentation") or "",
                "x": gx,
                "y": gy,
                "ancho": gw,
                "alto": gh,
                "atributos": atributos,
                "metodos": metodos,
                "valores_enum": valores_enum,
            }
        )

    # 3. Notas UML (ownedComment dentro del modelo, excluyendo perfiles en xmi:Extension)
    modelo_uml = next((n for n in raiz if _local(n.tag) == "Model"), raiz)
    for el in modelo_uml.iter():
        if _local(el.tag) != "ownedComment":
            continue
        xid = _xmi_attr(el, "id")
        meta = ea_elementos.get(xid, {})
        texto = (el.get("body") or meta.get("documentation") or "").strip()
        if not texto:
            for h in el:
                if _local(h.tag) == "body" and h.text:
                    texto = h.text.strip()
                    break
        if not texto:
            continue
        conectada_id = None
        ann = (el.get("annotatedElement") or "").strip()
        for ref in ann.split():
            if ref in xmi_a_clase_id:
                conectada_id = xmi_a_clase_id[ref]
                break
        if not conectada_id:
            for h in el:
                if _local(h.tag) == "annotatedElement":
                    ref = _xmi_attr(h, "idref")
                    if ref in xmi_a_clase_id:
                        conectada_id = xmi_a_clase_id[ref]
                        break
        gx, gy, gw, gh = geometrias.get(xid, (60.0, 380.0 + len(notas) * 110.0, 220.0, 90.0))
        xmi_a_nota_id[xid] = len(notas)
        notas.append(
            {
                "id": f"nota_{len(notas) + 1}",
                "texto": texto,
                "x": gx,
                "y": gy,
                "ancho": gw,
                "alto": gh,
                "conectada_a_id": conectada_id,
            }
        )

    # Respaldo: notas presentes solo en <xmi:Extension><elements><element sType="Note">
    for ref, meta in ea_elementos.items():
        if ref in xmi_a_nota_id:
            continue
        if (meta.get("sType") or "").lower() == "note" or _es_tipo_uml(meta.get("xmi_type") or "", {"Note"}):
            texto = (meta.get("documentation") or "").strip()
            if texto:
                gx, gy, gw, gh = geometrias.get(ref, (60.0, 380.0 + len(notas) * 110.0, 220.0, 90.0))
                xmi_a_nota_id[ref] = len(notas)
                notas.append(
                    {
                        "id": f"nota_{len(notas) + 1}",
                        "texto": texto,
                        "x": gx,
                        "y": gy,
                        "ancho": gw,
                        "alto": gh,
                        "conectada_a_id": None,
                    }
                )

    # 4. Relaciones UML 2.1 (herencias, realizaciones, dependencias y asociaciones)
    conectores_procesados: set[str] = set()

    for orig_cid, sup_xmi, gid in herencias_pendientes:
        dest_cid = xmi_a_clase_id.get(sup_xmi)
        if dest_cid:
            cm = ea_conectores.get(gid, {})
            if gid:
                conectores_procesados.add(gid)
            relaciones.append(
                {
                    "id": f"rel_{len(relaciones) + 1}",
                    "tipo": "herencia",
                    "origen_id": orig_cid,
                    "destino_id": dest_cid,
                    "etiqueta": cm.get("mt") or cm.get("name") or "",
                    "multiplicidad_origen": "",
                    "multiplicidad_destino": "",
                    "rol_origen": "",
                    "rol_destino": "",
                }
            )

    for orig_cid, sup_xmi, etiq in realizaciones_pendientes:
        dest_cid = xmi_a_clase_id.get(sup_xmi)
        if dest_cid:
            relaciones.append(
                {
                    "id": f"rel_{len(relaciones) + 1}",
                    "tipo": "realizacion",
                    "origen_id": orig_cid,
                    "destino_id": dest_cid,
                    "etiqueta": etiq,
                    "multiplicidad_origen": "",
                    "multiplicidad_destino": "",
                    "rol_origen": "",
                    "rol_destino": "",
                }
            )

    for el in raiz.iter():
        if _local(el.tag) != "packagedElement":
            continue
        xtype = _xmi_attr(el, "type")
        xid = _xmi_attr(el, "id")

        if _es_tipo_uml(xtype, {"Realization", "InterfaceRealization", "Dependency", "Usage"}):
            cli = xmi_a_clase_id.get(el.get("client") or "")
            sup = xmi_a_clase_id.get(el.get("supplier") or el.get("contract") or "")
            if cli and sup:
                cm = ea_conectores.get(xid, {})
                if xid:
                    conectores_procesados.add(xid)
                ea_t = (cm.get("ea_type") or "").lower()
                es_real = _es_tipo_uml(xtype, {"Realization", "InterfaceRealization"}) or "realis" in ea_t
                relaciones.append(
                    {
                        "id": f"rel_{len(relaciones) + 1}",
                        "tipo": "realizacion" if es_real else "dependencia",
                        "origen_id": cli,
                        "destino_id": sup,
                        "etiqueta": el.get("name") or cm.get("mt") or "",
                        "multiplicidad_origen": "",
                        "multiplicidad_destino": "",
                        "rol_origen": "",
                        "rol_destino": "",
                    }
                )
        elif _es_tipo_uml(xtype, {"Association", "AssociationClass"}):
            cm = ea_conectores.get(xid, {})
            if xid:
                conectores_procesados.add(xid)
            extremos: list[tuple[etree._Element, str]] = []
            for h in el:
                if _local(h.tag) == "ownedEnd":
                    tref = h.get("type") or ""
                    if not tref:
                        for sub in h:
                            if _local(sub.tag) == "type":
                                tref = _xmi_attr(sub, "idref")
                                break
                    extremos.append((h, tref))
            if len(extremos) < 2:
                # Resolver memberEnd referenciando ownedAttribute en las clases
                vistos_end = {_xmi_attr(e[0], "id") for e in extremos}
                for h in el:
                    if _local(h.tag) == "memberEnd":
                        mref = _xmi_attr(h, "idref")
                        if mref and mref not in vistos_end and mref in propiedades_por_id:
                            pel, _ = propiedades_por_id[mref]
                            tref = pel.get("type") or ""
                            if not tref:
                                for sub in pel:
                                    if _local(sub.tag) == "type":
                                        tref = _xmi_attr(sub, "idref")
                                        break
                            extremos.append((pel, tref))
                            vistos_end.add(mref)
            if len(extremos) < 2:
                continue

            (e_src, src_xmi), (e_dst, dst_xmi) = extremos[0], extremos[1]
            # Si EA connector especifica explícitamente source/target, alinear orden
            if cm.get("source_id") == dst_xmi and cm.get("target_id") == src_xmi:
                (e_src, src_xmi), (e_dst, dst_xmi) = (e_dst, dst_xmi), (e_src, src_xmi)

            src_cid = xmi_a_clase_id.get(src_xmi)
            dst_cid = xmi_a_clase_id.get(dst_xmi)
            if not src_cid or not dst_cid:
                continue

            cm_src_agg = (cm.get("source_agg") or "none").lower()
            cm_dst_agg = (cm.get("target_agg") or "none").lower()
            if cm_src_agg in {"composite", "shared"} or cm_dst_agg in {"composite", "shared"}:
                agg_src, agg_dst = cm_src_agg, cm_dst_agg
            else:
                agg_src = (e_src.get("aggregation") or "none").lower()
                agg_dst = (e_dst.get("aggregation") or "none").lower()
            if (cm.get("ea_type") or "").lower() == "aggregation" and agg_src == "none" and agg_dst == "none":
                agg_dst = "composite" if (cm.get("subtype") or "").lower() == "strong" else "shared"

            nav_src = (e_src.get("isNavigable") or cm.get("source_nav") or "true").lower() == "true"
            nav_dst = (e_dst.get("isNavigable") or cm.get("target_nav") or "true").lower() == "true"
            tipo_rel, invertir = clasificar_asociacion_xmi(
                agg_origen=agg_src,
                agg_destino=agg_dst,
                nav_origen=nav_src,
                nav_destino=nav_dst,
                direction_tag=cm.get("direction") or "",
            )
            m_src = _extraer_mult_extremo(e_src) or cm.get("source_mult") or cm.get("lb") or ""
            m_dst = _extraer_mult_extremo(e_dst) or cm.get("target_mult") or cm.get("rb") or ""
            r_src = e_src.get("name") or cm.get("source_rol") or limpiar_rol_ea(cm.get("lt"))
            r_dst = e_dst.get("name") or cm.get("target_rol") or limpiar_rol_ea(cm.get("rt"))
            if invertir:
                src_cid, dst_cid = dst_cid, src_cid
                m_src, m_dst = m_dst, m_src
                r_src, r_dst = r_dst, r_src

            asoc_cls_id = (
                xmi_a_clase_id.get(xid)
                if _es_tipo_uml(xtype, {"AssociationClass"})
                else (xmi_a_clase_id.get(cm.get("associationclass") or "") or asociaciones_por_clase.get(xid))
            )
            relaciones.append(
                {
                    "id": f"rel_{len(relaciones) + 1}",
                    "tipo": tipo_rel,
                    "origen_id": src_cid,
                    "destino_id": dst_cid,
                    "etiqueta": el.get("name") or cm.get("mt") or "",
                    "multiplicidad_origen": m_src,
                    "multiplicidad_destino": m_dst,
                    "rol_origen": r_src,
                    "rol_destino": r_dst,
                    "clase_asociativa_id": asoc_cls_id,
                }
            )

    # 5. Enlazar NoteLinks desde EA <connectors>
    for cid_conn, cm in ea_conectores.items():
        if cid_conn in conectores_procesados:
            continue
        if (cm.get("ea_type") or "").lower() == "notelink":
            s_ref, t_ref = cm.get("source_id") or "", cm.get("target_id") or ""
            if s_ref in xmi_a_nota_id and t_ref in xmi_a_clase_id:
                notas[xmi_a_nota_id[s_ref]]["conectada_a_id"] = xmi_a_clase_id[t_ref]
            elif t_ref in xmi_a_nota_id and s_ref in xmi_a_clase_id:
                notas[xmi_a_nota_id[t_ref]]["conectada_a_id"] = xmi_a_clase_id[s_ref]

    if not clases:
        raise XMIMalFormado(
            "No se encontraron clases UML válidas en el archivo XMI 2.1. "
            "Verifica que contenga un diagrama de clases exportado desde Enterprise Architect."
        )

    titulo_final = titulo_diagrama or nombre_archivo.rsplit(".", 1)[0] or "Diagrama importado XMI"
    modelo = {
        "esquema_version": 2,
        "clases": clases,
        "relaciones": relaciones,
        "notas": notas,
        "metadatos": {"origen_importacion": "xmi_ea_2_1"},
    }
    return ResultadoImportacionXMI(
        titulo=titulo_final,
        modelo=modelo,
        total_clases=len(clases),
        total_relaciones=len(relaciones),
        total_notas=len(notas),
        advertencias=advertencias,
    )
