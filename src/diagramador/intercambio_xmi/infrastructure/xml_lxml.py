"""Parser y serializador seguro XMI 1.1 (Enterprise Architect) usando lxml."""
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
    normalizar_tipo_desde_xmi,
    parsear_geometria_ea,
    serializar_especificacion_metodo,
    visibilidad_a_xmi,
    xmi_a_visibilidad,
)

NS_UML = "omg.org/UML1.3"
NSMAP = {"UML": NS_UML}


def _tag_uml(nombre: str) -> str:
    return f"{{{NS_UML}}}{nombre}"


def _nombre_local(tag: str) -> str:
    if not isinstance(tag, str):
        return ""
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def _leer_tagged_values(elemento: etree._Element) -> dict[str, str]:
    tags: dict[str, str] = {}
    # No heredar tags de atributos, parámetros ni extremos de una relación.
    for grupo in elemento:
        if _nombre_local(grupo.tag) != "ModelElement.taggedValue":
            continue
        for tv in grupo:
            if _nombre_local(tv.tag) != "TaggedValue":
                continue
            clave = (tv.get("tag") or "").strip()
            valor = tv.get("value")
            if clave and valor is not None:
                tags[clave] = valor
    return tags


def _agregar_tv(contenedor: etree._Element, tag: str, value: str) -> None:
    etree.SubElement(contenedor, _tag_uml("TaggedValue"), tag=tag, value=str(value))


def exportar_a_xmi_ea(modelo: dict, titulo: str = "Diagrama UML", *, diagrama_id: str | None = None) -> str:
    """Serializa el modelo UML 2.5 interno a XMI 1.1 compatible con Enterprise Architect."""
    ahora = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    # Los ids EA deben ser GUID y únicos entre paquetes/documentos, no constantes.
    espacio = uuid5(NAMESPACE_URL, f"diagramador:{diagrama_id}") if diagrama_id else uuid4()

    def eid(categoria: str, identificador: str, prefijo: str = "EAID") -> str:
        return f"{prefijo}_{str(uuid5(espacio, f'{categoria}:{identificador}')).upper().replace('-', '_')}"

    def guid(categoria: str, identificador: str) -> str:
        return "{" + str(uuid5(espacio, f"{categoria}:{identificador}")).upper() + "}"

    pkg_id = eid("paquete", "modelo", "EAPK")
    raiz = etree.Element("XMI", nsmap=NSMAP)
    raiz.set("xmi.version", "1.1")
    raiz.set("timestamp", ahora)

    header = etree.SubElement(raiz, "XMI.header")
    doc = etree.SubElement(header, "XMI.documentation")
    etree.SubElement(doc, "XMI.exporter").text = "Enterprise Architect"
    etree.SubElement(doc, "XMI.exporterVersion").text = "2.5"

    content = etree.SubElement(raiz, "XMI.content")
    uml_model = etree.SubElement(
        content,
        _tag_uml("Model"),
        name="EA Model",
        **{"xmi.id": pkg_id.replace("EAPK_", "MX_EAID_", 1)},
    )
    root_owned = etree.SubElement(uml_model, _tag_uml("Namespace.ownedElement"))
    etree.SubElement(
        root_owned,
        _tag_uml("Class"),
        name="EARootClass",
        **{"xmi.id": "EAID_11111111_5487_4080_A7F4_41526CB0AA00"},
        isRoot="true",
        isLeaf="false",
        isAbstract="false",
    )

    pkg = etree.SubElement(
        root_owned,
        _tag_uml("Package"),
        name=titulo or "Diagrama UML",
        **{"xmi.id": pkg_id},
        visibility="public",
        isRoot="false",
        isLeaf="false",
        isAbstract="false",
    )
    pkg_tvs = etree.SubElement(pkg, _tag_uml("ModelElement.taggedValue"))
    for tag, valor in {"ea_package_id": "1", "created": ahora, "modified": ahora,
                       "version": "1.0", "ea_stype": "Public", "gentype": "Java"}.items():
        _agregar_tv(pkg_tvs, tag, valor)
    owned = etree.SubElement(pkg, _tag_uml("Namespace.ownedElement"))

    clases = modelo.get("clases") or []
    relaciones = modelo.get("relaciones") or []
    notas = modelo.get("notas") or []
    for elementos in (clases, relaciones, notas):
        ids = [str(e.get("id") or "") for e in elementos]
        if not all(ids) or len(ids) != len(set(ids)):
            raise XMIMalFormado("El modelo tiene elementos sin identificador o identificadores repetidos.")

    mapa_clase_xmi = {str(c.get("id") or ""): eid("clase", str(c.get("id") or "")) for c in clases}
    mapa_tipo_clase = {str(c.get("nombre") or ""): mapa_clase_xmi[str(c.get("id") or "")] for c in clases}
    mapa_relacion_xmi = {str(r.get("id") or ""): eid("relacion", str(r.get("id") or "")) for r in relaciones}
    mapa_asociativas = {str(r["clase_asociativa_id"]): mapa_relacion_xmi[str(r.get("id") or "")]
                      for r in relaciones if r.get("clase_asociativa_id")}
    # Registro de DataTypes usados, sin duplicar tipos que son clases reales.
    datatypes: dict[str, str] = {}

    def ref_tipo(nombre_tipo: str) -> str:
        t = (nombre_tipo or "String").strip()
        if t in mapa_tipo_clase:
            return mapa_tipo_clase[t]
        if t not in datatypes:
            datatypes[t] = f"eaxmiid_{len(datatypes)}"
        return datatypes[t]

    for cls in clases:
        cid = str(cls.get("id") or "")
        xmi_id = mapa_clase_xmi[cid]

        tipo_el = cls.get("tipo_elemento") or "clase"
        tag_clase = "Interface" if tipo_el == "interfaz" else "Class"
        el = etree.SubElement(
            owned,
            _tag_uml(tag_clase),
            name=str(cls.get("nombre") or "Clase"),
            **{"xmi.id": xmi_id},
            visibility="public",
            namespace=pkg_id,
            isRoot="false",
            isLeaf="false",
            isAbstract="true" if tipo_el == "abstracta" else "false",
        )
        tvs = etree.SubElement(el, _tag_uml("ModelElement.taggedValue"))
        _agregar_tv(tvs, "ea_stype", "Interface" if tipo_el == "interfaz" else ("Enumeration" if tipo_el == "enumeracion" else "Class"))
        _agregar_tv(tvs, "diagramador_tipo_elemento", tipo_el)
        _agregar_tv(tvs, "package", pkg_id)
        _agregar_tv(tvs, "package_name", titulo or "Diagrama UML")
        _agregar_tv(tvs, "ea_eleType", "element")
        if cid in mapa_asociativas:
            _agregar_tv(tvs, "conID", mapa_asociativas[cid])
        estereotipo = (cls.get("estereotipo") or "").strip()
        if tipo_el == "enumeracion" and not estereotipo:
            estereotipo = "enumeration"
        if estereotipo:
            _agregar_tv(tvs, "stereotype", estereotipo)
        if cls.get("descripcion"):
            _agregar_tv(tvs, "documentation", cls["descripcion"])

        features = etree.SubElement(el, _tag_uml("Classifier.feature"))
        if tipo_el == "enumeracion":
            for idx, val in enumerate(cls.get("valores_enum") or []):
                atr_el = etree.SubElement(
                    features,
                    _tag_uml("Attribute"),
                    name=str(val),
                    visibility="public",
                    ownerScope="instance",
                )
                atr_tvs = etree.SubElement(atr_el, _tag_uml("ModelElement.taggedValue"))
                _agregar_tv(atr_tvs, "stereotype", "enum")
                _agregar_tv(atr_tvs, "position", str(idx))
                _agregar_tv(atr_tvs, "ea_guid", guid("literal", f"{cid}:{idx}"))
        else:
            for idx, atr in enumerate(cls.get("atributos") or []):
                atr_el = etree.SubElement(
                    features,
                    _tag_uml("Attribute"),
                    name=str(atr.get("nombre") or "campo"),
                    visibility=visibilidad_a_xmi(atr.get("visibilidad", "-")),
                    ownerScope="classifier" if atr.get("es_estatico") else "instance",
                )
                sft = etree.SubElement(atr_el, _tag_uml("StructuralFeature.type"))
                etree.SubElement(sft, _tag_uml("Classifier"), **{"xmi.idref": ref_tipo(atr.get("tipo", "String"))})
                atr_tvs = etree.SubElement(atr_el, _tag_uml("ModelElement.taggedValue"))
                _agregar_tv(atr_tvs, "type", str(atr.get("tipo") or "String"))
                _agregar_tv(atr_tvs, "ea_guid", guid("atributo", f"{cid}:{atr.get('id') or idx}"))
                _agregar_tv(atr_tvs, "static", "1" if atr.get("es_estatico") else "0")
                _agregar_tv(atr_tvs, "pk", "true" if atr.get("es_clave_primaria") else "false")
                _agregar_tv(atr_tvs, "nullable", "false" if atr.get("requerido") else "true")
                if atr.get("valor_inicial") is not None:
                    _agregar_tv(atr_tvs, "initial", str(atr["valor_inicial"]))
                if atr.get("multiplicidad"):
                    _agregar_tv(atr_tvs, "diagramador_multiplicidad", str(atr["multiplicidad"]))
                _agregar_tv(atr_tvs, "position", str(idx))

            for idx, met in enumerate(cls.get("metodos") or []):
                op_el = etree.SubElement(
                    features,
                    _tag_uml("Operation"),
                    name=str(met.get("nombre") or "operacion"),
                    visibility=visibilidad_a_xmi(met.get("visibilidad", "+")),
                    ownerScope="classifier" if met.get("es_estatico") else "instance",
                    isAbstract="true" if met.get("es_abstracto") else "false",
                )
                op_tvs = etree.SubElement(op_el, _tag_uml("ModelElement.taggedValue"))
                retorno = str(met.get("tipo_retorno") or "void")
                _agregar_tv(op_tvs, "type", retorno)
                mid = str(met.get("id") or idx)
                _agregar_tv(op_tvs, "ea_guid", guid("metodo", f"{cid}:{mid}"))
                _agregar_tv(op_tvs, "position", str(idx))
                spec_json = serializar_especificacion_metodo(met.get("especificacion"))
                if spec_json:
                    _agregar_tv(op_tvs, "diagramador_especificacion", spec_json)

                params_el = etree.SubElement(op_el, _tag_uml("BehavioralFeature.parameter"))
                ret_p = etree.SubElement(params_el, _tag_uml("Parameter"), kind="return", visibility="public")
                ret_t = etree.SubElement(ret_p, _tag_uml("Parameter.type"))
                etree.SubElement(ret_t, _tag_uml("Classifier"), **{"xmi.idref": ref_tipo(retorno)})
                ret_tvs = etree.SubElement(ret_p, _tag_uml("ModelElement.taggedValue"))
                _agregar_tv(ret_tvs, "type", retorno)
                _agregar_tv(ret_tvs, "ea_guid", guid("retorno", f"{cid}:{mid}"))

                for p_idx, param in enumerate(met.get("parametros") or [], start=1):
                    p_tipo = str(param.get("tipo") or "String")
                    p_el = etree.SubElement(
                        params_el,
                        _tag_uml("Parameter"),
                        name=str(param.get("nombre") or f"arg{p_idx}"),
                        kind="in",
                        visibility="public",
                    )
                    pt = etree.SubElement(p_el, _tag_uml("Parameter.type"))
                    etree.SubElement(pt, _tag_uml("Classifier"), **{"xmi.idref": ref_tipo(p_tipo)})
                    p_tvs = etree.SubElement(p_el, _tag_uml("ModelElement.taggedValue"))
                    _agregar_tv(p_tvs, "type", p_tipo)
                    _agregar_tv(p_tvs, "pos", str(p_idx))
                    _agregar_tv(p_tvs, "ea_guid", guid("parametro", f"{cid}:{mid}:{p_idx}"))
                    _agregar_tv(p_tvs, "diagramador_requerido", "true" if param.get("requerido", True) else "false")
                    if param.get("valor_defecto") is not None:
                        _agregar_tv(p_tvs, "diagramador_valor_defecto", str(param["valor_defecto"]))

    # Relaciones (los 7 tipos UML 2.5 sin pérdida)
    for rel in relaciones:
        orig_xmi = mapa_clase_xmi.get(str(rel.get("origen_id") or ""))
        dest_xmi = mapa_clase_xmi.get(str(rel.get("destino_id") or ""))
        if not orig_xmi or not dest_xmi:
            raise XMIMalFormado("Hay una relación con un extremo inexistente. Corrige el modelo antes de exportar.")
        rel_xmi = mapa_relacion_xmi[str(rel.get("id") or "")]
        tipo_rel = (rel.get("tipo") or "asociacion").lower()

        if tipo_rel == "herencia":
            gen = etree.SubElement(
                owned,
                _tag_uml("Generalization"),
                **{"xmi.id": rel_xmi},
                subtype=orig_xmi,
                supertype=dest_xmi,
                visibility="public",
            )
            tvs = etree.SubElement(gen, _tag_uml("ModelElement.taggedValue"))
            _agregar_tv(tvs, "ea_type", "Generalization")
            if rel.get("etiqueta"):
                _agregar_tv(tvs, "name", rel["etiqueta"])
        elif tipo_rel in {"dependencia", "realizacion"}:
            dep = etree.SubElement(
                owned,
                _tag_uml("Dependency"),
                **{"xmi.id": rel_xmi},
                client=orig_xmi,
                supplier=dest_xmi,
                visibility="public",
            )
            if rel.get("etiqueta"):
                dep.set("name", str(rel["etiqueta"]))
            tvs = etree.SubElement(dep, _tag_uml("ModelElement.taggedValue"))
            _agregar_tv(tvs, "ea_type", "Realisation" if tipo_rel == "realizacion" else "Dependency")
            if tipo_rel == "realizacion":
                _agregar_tv(tvs, "stereotype", "realize")
        else:
            assoc = etree.SubElement(
                owned,
                _tag_uml("Association"),
                **{"xmi.id": rel_xmi},
                visibility="public",
            )
            if rel.get("etiqueta"):
                assoc.set("name", str(rel["etiqueta"]))
            tvs = etree.SubElement(assoc, _tag_uml("ModelElement.taggedValue"))
            _agregar_tv(tvs, "ea_type", "Aggregation" if tipo_rel in {"agregacion", "composicion"} else "Association")
            _agregar_tv(
                tvs,
                "direction",
                "Source -> Destination" if tipo_rel == "dirigida" else "Unspecified",
            )
            asoc_cls_id = mapa_clase_xmi.get(str(rel.get("clase_asociativa_id") or ""))
            if asoc_cls_id:
                _agregar_tv(tvs, "associationclass", asoc_cls_id)

            conn = etree.SubElement(assoc, _tag_uml("Association.connection"))
            agg_origen = "shared" if tipo_rel == "agregacion" else ("composite" if tipo_rel == "composicion" else "none")
            end_src = etree.SubElement(
                conn,
                _tag_uml("AssociationEnd"),
                visibility="public",
                multiplicity=str(rel.get("multiplicidad_origen") or "1"),
                aggregation=agg_origen,
                isNavigable="false" if tipo_rel == "dirigida" else "true",
                type=orig_xmi,
            )
            if rel.get("rol_origen"):
                end_src.set("name", str(rel["rol_origen"]))
            src_tvs = etree.SubElement(end_src, _tag_uml("ModelElement.taggedValue"))
            _agregar_tv(src_tvs, "ea_end", "source")

            end_dst = etree.SubElement(
                conn,
                _tag_uml("AssociationEnd"),
                visibility="public",
                multiplicity=str(rel.get("multiplicidad_destino") or "*"),
                aggregation="none",
                isNavigable="true",
                type=dest_xmi,
            )
            if rel.get("rol_destino"):
                end_dst.set("name", str(rel["rol_destino"]))
            dst_tvs = etree.SubElement(end_dst, _tag_uml("ModelElement.taggedValue"))
            _agregar_tv(dst_tvs, "ea_end", "target")

    # Notas UML
    mapa_nota_xmi: dict[str, str] = {}
    for nota in notas:
        nid = str(nota.get("id") or "")
        n_xmi = eid("nota", nid)
        mapa_nota_xmi[nid] = n_xmi
        com = etree.SubElement(
            owned,
            _tag_uml("Comment"),
            **{"xmi.id": n_xmi},
            visibility="public",
        )
        tvs = etree.SubElement(com, _tag_uml("ModelElement.taggedValue"))
        _agregar_tv(tvs, "documentation", str(nota.get("texto") or ""))
        _agregar_tv(tvs, "ea_stype", "Note")
        conectado = mapa_clase_xmi.get(str(nota.get("conectada_a_id") or ""))
        if conectado:
            _agregar_tv(tvs, "diagramador_conectada_a", conectado)

    # DataTypes globales
    for nombre_dt, dt_id in datatypes.items():
        etree.SubElement(
            root_owned,
            _tag_uml("DataType"),
            **{"xmi.id": dt_id},
            name=nombre_dt,
            visibility="private",
        )

    # Diagrama con geometría exacta (Left/Top/Right/Bottom)
    diag = etree.SubElement(
        content,
        _tag_uml("Diagram"),
        name=titulo or "Diagrama UML",
        **{"xmi.id": eid("diagrama", "clases")},
        diagramType="ClassDiagram",
        owner=pkg_id,
        toolName="Enterprise Architect 2.5",
    )
    diag_elems = etree.SubElement(diag, _tag_uml("Diagram.element"))
    seq = 1
    for cls in clases:
        cid = str(cls.get("id") or "")
        etree.SubElement(
            diag_elems,
            _tag_uml("DiagramElement"),
            geometry=formatear_geometria_ea(
                float(cls.get("x", 80)),
                float(cls.get("y", 80)),
                float(cls.get("ancho", 230)),
                float(cls.get("alto", 150)),
            ),
            subject=mapa_clase_xmi[cid],
            seqno=str(seq),
        )
        seq += 1
    for nota in notas:
        nid = str(nota.get("id") or "")
        etree.SubElement(
            diag_elems,
            _tag_uml("DiagramElement"),
            geometry=formatear_geometria_ea(
                float(nota.get("x", 80)),
                float(nota.get("y", 360)),
                float(nota.get("ancho", 210)),
                float(nota.get("alto", 90)),
            ),
            subject=mapa_nota_xmi[nid],
            seqno=str(seq),
        )
        seq += 1

    # EA exporta también los conectores como objetos visuales del diagrama.
    for rel in relaciones:
        if str(rel.get("origen_id") or "") in mapa_clase_xmi and str(rel.get("destino_id") or "") in mapa_clase_xmi:
            etree.SubElement(diag_elems, _tag_uml("DiagramElement"),
                              subject=mapa_relacion_xmi[str(rel.get("id") or "")],
                              geometry="SX=0;SY=0;EX=0;EY=0;Path=;", style=";Hidden=0;")

    return etree.tostring(raiz, pretty_print=True, xml_declaration=True, encoding="UTF-8").decode("utf-8")


def importar_desde_xmi(contenido_bytes: bytes, nombre_archivo: str = "modelo.xmi") -> ResultadoImportacionXMI:
    """Importa XMI 1.1 de Enterprise Architect (o XMI 2.x básico) preservando clases, relaciones y geometría."""
    if not contenido_bytes or not contenido_bytes.strip():
        raise XMIMalFormado("El archivo XMI está vacío.")
    if len(contenido_bytes) > 10 * 1024 * 1024:
        raise XMIMalFormado("El archivo XMI supera el límite de 10 MB.")

    parser = etree.XMLParser(resolve_entities=False, load_dtd=False, no_network=True, recover=False)
    try:
        raiz = etree.fromstring(contenido_bytes, parser=parser)
    except etree.XMLSyntaxError as exc:
        raise XMIMalFormado(f"El XML/XMI tiene errores de sintaxis: {exc}") from exc
    if raiz.getroottree().docinfo.doctype:
        raise XMIMalFormado("No se admiten declaraciones DOCTYPE ni entidades XML externas en XMI.")

    # 1. Mapa de DataTypes (id -> nombre)
    datatypes: dict[str, str] = {}
    for el in raiz.iter():
        if _nombre_local(el.tag) in {"DataType", "Class", "Interface", "Enumeration"}:
            xid = el.get("xmi.id") or el.get("{http://schema.omg.org/spec/XMI/2.1}id")
            if xid and el.get("name"):
                datatypes[xid] = el.get("name")

    # 2. Geometría desde UML:DiagramElement
    geometrias: dict[str, tuple[float, float, float, float]] = {}
    titulo_diagrama = ""
    for el in raiz.iter():
        local = _nombre_local(el.tag)
        if local == "Diagram" and el.get("name") and not titulo_diagrama:
            titulo_diagrama = el.get("name").strip()
        elif local == "Package" and el.get("name") and not titulo_diagrama:
            titulo_diagrama = el.get("name").strip()
        elif local == "DiagramElement":
            subject = el.get("subject")
            geom = parsear_geometria_ea(el.get("geometry"))
            if subject and geom:
                geometrias[subject] = geom

    clases: list[dict] = []
    relaciones: list[dict] = []
    notas: list[dict] = []
    advertencias: list[str] = []
    xmi_a_clase_id: dict[str, str] = {}
    asociaciones_por_clase: dict[str, str] = {}
    indice_posicion = 0

    # 3. Clases, Interfaces y Enumeraciones
    for el in raiz.iter():
        local = _nombre_local(el.tag)
        if local not in {"Class", "Interface", "Enumeration"}:
            continue
        nombre = (el.get("name") or "").strip()
        if not nombre or nombre == "EARootClass":
            continue
        xid = el.get("xmi.id") or el.get("{http://schema.omg.org/spec/XMI/2.1}id") or f"cls_{indice_posicion}"
        if xid in xmi_a_clase_id:
            continue

        tags = _leer_tagged_values(el)
        ea_stype = (tags.get("ea_stype") or "").lower()
        stereotipo = (tags.get("stereotype") or "").strip()
        tipo_tag = (tags.get("diagramador_tipo_elemento") or "").lower()

        if tipo_tag in {"clase", "interfaz", "abstracta", "enumeracion"}:
            tipo_elemento = tipo_tag
        elif local == "Interface" or ea_stype == "interface" or stereotipo.lower() == "interface":
            tipo_elemento = "interfaz"
        elif local == "Enumeration" or ea_stype == "enumeration" or stereotipo.lower() in {"enumeration", "enum"}:
            tipo_elemento = "enumeracion"
        elif (el.get("isAbstract") or "").lower() == "true":
            tipo_elemento = "abstracta"
        else:
            tipo_elemento = "clase"

        clase_id = f"cls_{indice_posicion + 1}"
        xmi_a_clase_id[xid] = clase_id
        if tags.get("conID"):
            asociaciones_por_clase[tags["conID"]] = clase_id

        if xid in geometrias:
            gx, gy, gw, gh = geometrias[xid]
        else:
            gx = 60.0 + (indice_posicion % 3) * 290.0
            gy = 60.0 + (indice_posicion // 3) * 230.0
            gw, gh = 230.0, 150.0
        indice_posicion += 1

        atributos: list[dict] = []
        metodos: list[dict] = []
        valores_enum: list[str] = []

        for child in el.iter():
            clocal = _nombre_local(child.tag)
            if clocal == "Attribute":
                aname = (child.get("name") or "").strip()
                if not aname:
                    continue
                atags = _leer_tagged_values(child)
                if tipo_elemento == "enumeracion" or (atags.get("stereotype") or "").lower() == "enum":
                    valores_enum.append(aname)
                    continue
                tipo_attr = atags.get("type")
                if not tipo_attr:
                    for sub in child.iter():
                        if _nombre_local(sub.tag) == "Classifier" and sub.get("xmi.idref") in datatypes:
                            tipo_attr = datatypes[sub.get("xmi.idref")]
                            break
                pk_tag = (atags.get("pk") or "").lower() == "true"
                atributos.append(
                    {
                        "id": f"atr_{clase_id}_{len(atributos) + 1}",
                        "nombre": aname,
                        "tipo": normalizar_tipo_desde_xmi(tipo_attr),
                        "visibilidad": xmi_a_visibilidad(child.get("visibility")),
                        "es_estatico": child.get("ownerScope") == "classifier" or atags.get("static") == "1",
                        "es_clave_primaria": pk_tag,
                        "requerido": (atags.get("nullable") or "true").lower() == "false",
                        "valor_inicial": atags.get("initial"),
                        "multiplicidad": atags.get("diagramador_multiplicidad"),
                    }
                )
            elif clocal == "Operation":
                mname = (child.get("name") or "").strip()
                if not mname:
                    continue
                mtags = _leer_tagged_values(child)
                retorno = mtags.get("type") or "void"
                parametros: list[dict] = []
                for p in child.iter():
                    if _nombre_local(p.tag) != "Parameter":
                        continue
                    ptags = _leer_tagged_values(p)
                    ptipo = ptags.get("type")
                    if not ptipo:
                        for sub in p.iter():
                            if _nombre_local(sub.tag) == "Classifier" and sub.get("xmi.idref") in datatypes:
                                ptipo = datatypes[sub.get("xmi.idref")]
                                break
                    if (p.get("kind") or "").lower() == "return":
                        if ptipo:
                            retorno = ptipo
                    else:
                        pname = (p.get("name") or "").strip()
                        if pname:
                            parametros.append(
                                {"nombre": pname, "tipo": normalizar_tipo_desde_xmi(ptipo),
                                 "requerido": ptags.get("diagramador_requerido", "true").lower() == "true",
                                 "valor_defecto": ptags.get("diagramador_valor_defecto")}
                            )
                metodos.append(
                    {
                        "id": f"met_{clase_id}_{len(metodos) + 1}",
                        "nombre": mname,
                        "visibilidad": xmi_a_visibilidad(child.get("visibility")),
                        "tipo_retorno": normalizar_tipo_desde_xmi(retorno),
                        "parametros": parametros,
                        "es_estatico": child.get("ownerScope") == "classifier",
                        "es_abstracto": (child.get("isAbstract") or "").lower() == "true",
                        "especificacion": deserializar_especificacion_metodo(
                            mtags.get("diagramador_especificacion")
                        ),
                    }
                )

        # Si ninguna PK explícita y hay un atributo `id`, marcarlo como PK para JPA
        if tipo_elemento == "clase" and atributos and not any(a["es_clave_primaria"] for a in atributos):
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
                "descripcion": tags.get("documentation") or "",
                "x": gx,
                "y": gy,
                "ancho": gw,
                "alto": gh,
                "atributos": atributos,
                "metodos": metodos,
                "valores_enum": valores_enum,
            }
        )

    # 4. Relaciones (Association, Generalization, Dependency / Realisation)
    for el in raiz.iter():
        local = _nombre_local(el.tag)
        if local == "Generalization":
            sub_id = xmi_a_clase_id.get(el.get("subtype") or "")
            sup_id = xmi_a_clase_id.get(el.get("supertype") or "")
            if sub_id and sup_id:
                tags = _leer_tagged_values(el)
                relaciones.append(
                    {
                        "id": f"rel_{len(relaciones) + 1}",
                        "tipo": "herencia",
                        "origen_id": sub_id,
                        "destino_id": sup_id,
                        "etiqueta": el.get("name") or tags.get("name") or "",
                        "multiplicidad_origen": "",
                        "multiplicidad_destino": "",
                        "rol_origen": "",
                        "rol_destino": "",
                    }
                )
        elif local in {"Dependency", "Abstraction"}:
            cli_id = xmi_a_clase_id.get(el.get("client") or "")
            sup_id = xmi_a_clase_id.get(el.get("supplier") or "")
            if cli_id and sup_id:
                tags = _leer_tagged_values(el)
                ea_type = (tags.get("ea_type") or "").lower()
                st = (tags.get("stereotype") or "").lower()
                tipo_rel = "realizacion" if (local == "Abstraction" or "realis" in ea_type or "realiz" in st) else "dependencia"
                relaciones.append(
                    {
                        "id": f"rel_{len(relaciones) + 1}",
                        "tipo": tipo_rel,
                        "origen_id": cli_id,
                        "destino_id": sup_id,
                        "etiqueta": el.get("name") or "",
                        "multiplicidad_origen": "",
                        "multiplicidad_destino": "",
                        "rol_origen": "",
                        "rol_destino": "",
                    }
                )
        elif local == "Association":
            extremos = [c for c in el.iter() if _nombre_local(c.tag) == "AssociationEnd"]
            if len(extremos) < 2:
                continue
            tags = _leer_tagged_values(el)
            # Identificar extremo origen y destino por ea_end si existe
            e_src, e_dst = extremos[0], extremos[1]
            for ext in extremos:
                etags = _leer_tagged_values(ext)
                if etags.get("ea_end") == "source":
                    e_src = ext
                elif etags.get("ea_end") == "target":
                    e_dst = ext

            src_cid = xmi_a_clase_id.get(e_src.get("type") or "")
            dst_cid = xmi_a_clase_id.get(e_dst.get("type") or "")
            if not src_cid or not dst_cid:
                continue

            tipo_rel, invertir = clasificar_asociacion_xmi(
                agg_origen=e_src.get("aggregation") or "none",
                agg_destino=e_dst.get("aggregation") or "none",
                nav_origen=(e_src.get("isNavigable") or "true").lower() == "true",
                nav_destino=(e_dst.get("isNavigable") or "true").lower() == "true",
                direction_tag=tags.get("direction") or "",
            )
            if invertir:
                e_src, e_dst = e_dst, e_src
                src_cid, dst_cid = dst_cid, src_cid

            asoc_cls_xmi = tags.get("associationclass") or ""
            asoc_cls_id = xmi_a_clase_id.get(asoc_cls_xmi) or asociaciones_por_clase.get(el.get("xmi.id") or "")
            relaciones.append(
                {
                    "id": f"rel_{len(relaciones) + 1}",
                    "tipo": tipo_rel,
                    "origen_id": src_cid,
                    "destino_id": dst_cid,
                    "etiqueta": el.get("name") or "",
                    "multiplicidad_origen": e_src.get("multiplicity") or tags.get("lb") or "",
                    "multiplicidad_destino": e_dst.get("multiplicity") or tags.get("rb") or "",
                    "rol_origen": e_src.get("name") or "",
                    "rol_destino": e_dst.get("name") or "",
                    "clase_asociativa_id": asoc_cls_id,
                }
            )
        elif local == "Comment":
            tags = _leer_tagged_values(el)
            texto = (tags.get("documentation") or el.get("body") or el.get("name") or "").strip()
            if texto:
                xid = el.get("xmi.id") or ""
                gx, gy, gw, gh = geometrias.get(xid, (60.0, 380.0 + len(notas) * 110.0, 220.0, 90.0))
                notas.append(
                    {
                        "id": f"nota_{len(notas) + 1}",
                        "texto": texto,
                        "x": gx,
                        "y": gy,
                        "ancho": gw,
                        "alto": gh,
                        "conectada_a_id": xmi_a_clase_id.get(tags.get("diagramador_conectada_a", "")),
                    }
                )

    if not clases:
        raise XMIMalFormado(
            "No se encontraron clases UML válidas en el archivo XMI. Verifica que provenga de Enterprise Architect o XMI 1.1."
        )

    titulo_final = titulo_diagrama or nombre_archivo.rsplit(".", 1)[0] or "Diagrama importado XMI"
    modelo = {
        "esquema_version": 2,
        "clases": clases,
        "relaciones": relaciones,
        "notas": notas,
        "metadatos": {"origen_importacion": "xmi_ea_1_1"},
    }
    return ResultadoImportacionXMI(
        titulo=titulo_final,
        modelo=modelo,
        total_clases=len(clases),
        total_relaciones=len(relaciones),
        total_notas=len(notas),
        advertencias=advertencias,
    )
