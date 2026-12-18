"""Contrato de intercambio comprobable contra el formato de referencia del parcial."""
from pathlib import Path
import re

from lxml import etree
import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from diagramador.diagramas import api as diagramas_api
from diagramador.intercambio_xmi.infrastructure.xml_lxml import (
    exportar_a_xmi_21,
    exportar_a_xmi_ea,
    importar_desde_xmi,
)


def _modelo_completo_uml25() -> dict:
    return {
        "clases": [
            {
                "id": "c1",
                "nombre": "Cliente",
                "tipo_elemento": "clase",
                "x": 80,
                "y": 100,
                "ancho": 230,
                "alto": 150,
                "descripcion": "Cliente con ñ y tildes: dirección",
                "atributos": [
                    {"id": "a1", "nombre": "id", "tipo": "UUID", "visibilidad": "-", "es_clave_primaria": True, "requerido": True},
                    {"id": "a2", "nombre": "direccion", "tipo": "String", "visibilidad": "-", "requerido": True, "valor_inicial": "S/D", "multiplicidad": "1"},
                ],
                "metodos": [
                    {
                        "id": "m1",
                        "nombre": "registrar",
                        "visibilidad": "+",
                        "tipo_retorno": "Boolean",
                        "parametros": [{"nombre": "activo", "tipo": "Boolean", "requerido": False, "valor_defecto": "true"}],
                    }
                ],
            },
            {
                "id": "c2",
                "nombre": "Pedido",
                "tipo_elemento": "clase",
                "x": 420,
                "y": 100,
                "ancho": 230,
                "alto": 140,
                "atributos": [{"id": "a3", "nombre": "total", "tipo": "BigDecimal", "visibilidad": "-"}],
                "metodos": [],
            },
            {
                "id": "c3",
                "nombre": "EstadoPedido",
                "tipo_elemento": "enumeracion",
                "x": 740,
                "y": 100,
                "ancho": 190,
                "alto": 120,
                "valores_enum": ["PENDIENTE", "PAGADO", "CANCELADO"],
            },
            {
                "id": "c4",
                "nombre": "Notificable",
                "tipo_elemento": "interfaz",
                "x": 80,
                "y": 330,
                "ancho": 200,
                "alto": 100,
                "metodos": [{"id": "m2", "nombre": "notificar", "visibilidad": "+", "tipo_retorno": "void", "es_abstracto": True, "parametros": []}],
            },
            {
                "id": "c5",
                "nombre": "EntidadBase",
                "tipo_elemento": "abstracta",
                "x": 260,
                "y": 10,
                "ancho": 190,
                "alto": 90,
                "atributos": [],
                "metodos": [{"id": "m3", "nombre": "validar", "visibilidad": "#", "tipo_retorno": "Boolean", "es_abstracto": True, "parametros": []}],
            },
            {
                "id": "c6",
                "nombre": "ItemPedido",
                "tipo_elemento": "clase",
                "x": 420,
                "y": 320,
                "ancho": 210,
                "alto": 120,
                "atributos": [{"id": "a4", "nombre": "cantidad", "tipo": "Integer", "visibilidad": "-"}],
                "metodos": [],
            },
            {
                "id": "c7",
                "nombre": "Producto",
                "tipo_elemento": "clase",
                "x": 740,
                "y": 320,
                "ancho": 210,
                "alto": 120,
                "atributos": [{"id": "a5", "nombre": "sku", "tipo": "String", "visibilidad": "-"}],
                "metodos": [],
            },
        ],
        "relaciones": [
            {"id": "r1", "tipo": "composicion", "origen_id": "c1", "destino_id": "c2", "multiplicidad_origen": "1", "multiplicidad_destino": "0..*", "rol_origen": "cliente", "rol_destino": "pedidos", "etiqueta": "realiza"},
            {"id": "r2", "tipo": "herencia", "origen_id": "c1", "destino_id": "c5"},
            {"id": "r3", "tipo": "realizacion", "origen_id": "c2", "destino_id": "c4"},
            {"id": "r4", "tipo": "dependencia", "origen_id": "c2", "destino_id": "c3", "etiqueta": "usa"},
            {"id": "r5", "tipo": "asociacion", "origen_id": "c2", "destino_id": "c7", "clase_asociativa_id": "c6", "multiplicidad_origen": "*", "multiplicidad_destino": "*"},
            {"id": "r6", "tipo": "agregacion", "origen_id": "c2", "destino_id": "c7", "multiplicidad_origen": "0..*", "multiplicidad_destino": "1..*"},
            {"id": "r7", "tipo": "dirigida", "origen_id": "c1", "destino_id": "c3", "multiplicidad_origen": "1", "multiplicidad_destino": "0..1"},
        ],
        "notas": [{"id": "n1", "texto": "Nota con ñ y tildes: validación", "x": 80, "y": 470, "ancho": 240, "alto": 90, "conectada_a_id": "c1"}],
    }


def test_ids_guids_geometria_referencias_y_lectura_sin_perder_campos():
    modelo = {
        "clases": [
            {"id": "c1", "nombre": "Cliente", "tipo_elemento": "clase", "x": -25, "y": 0, "ancho": 120, "alto": 85,
             "atributos": [{"id": "a1", "nombre": "pedido", "tipo": "Pedido", "requerido": True, "valor_inicial": "nuevo", "multiplicidad": "1"}],
             "metodos": [{"id": "m1", "nombre": "calcular", "tipo_retorno": "Double", "parametros": [{"nombre": "cantidad", "tipo": "Integer", "requerido": False, "valor_defecto": "1"}]}]},
            {"id": "c2", "nombre": "Pedido", "tipo_elemento": "clase"},
            {"id": "c3", "nombre": "Detalle", "tipo_elemento": "clase"},
        ],
        "relaciones": [{"id": "r1", "tipo": "asociacion", "origen_id": "c1", "destino_id": "c2", "clase_asociativa_id": "c3",
                        "multiplicidad_origen": "0..*", "multiplicidad_destino": "0..*"}],
        "notas": [{"id": "n1", "texto": "Revisar importación", "conectada_a_id": "c1"}],
    }
    xml = exportar_a_xmi_ea(modelo, "Prueba", diagrama_id="diagrama-1")
    raiz = etree.fromstring(xml.encode())
    ns = {"UML": "omg.org/UML1.3"}
    ids = raiz.xpath('//*[@xmi.id]/@xmi.id')
    assert len(ids) == len(set(ids))
    assert all(re.fullmatch(r"(?:EAID|EAPK|MX_EAID)_[0-9A-Fa-f]{8}(?:_[0-9A-Fa-f]{4}){3}_[0-9A-Fa-f]{12}", i) or i.startswith("eaxmiid_") for i in ids)
    assert set(raiz.xpath('//*[@xmi.idref]/@xmi.idref')) <= set(ids)
    relid = raiz.xpath('//UML:Association/@xmi.id', namespaces=ns)[0]
    assert relid in raiz.xpath('//UML:DiagramElement/@subject', namespaces=ns)
    otro = etree.fromstring(exportar_a_xmi_ea(modelo, "Prueba", diagrama_id="diagrama-2").encode())
    assert raiz.xpath('//UML:Package/@xmi.id', namespaces=ns) != otro.xpath('//UML:Package/@xmi.id', namespaces=ns)
    resultado = importar_desde_xmi(xml.encode()).modelo
    cliente = next(c for c in resultado["clases"] if c["nombre"] == "Cliente")
    assert (cliente["x"], cliente["y"], cliente["ancho"], cliente["alto"]) == (-25, 0, 120, 85)
    assert cliente["atributos"][0]["requerido"] and cliente["atributos"][0]["valor_inicial"] == "nuevo"
    assert cliente["metodos"][0]["parametros"][0]["valor_defecto"] == "1"
    assert cliente["metodos"][0]["parametros"][0]["requerido"] is False
    assert resultado["notas"][0]["conectada_a_id"] == cliente["id"]
    assert resultado["relaciones"][0]["clase_asociativa_id"]


def test_importar_archivo_real_del_segundo_parcial_si_esta_disponible():
    archivo = Path(__file__).resolve().parents[6] / "Parciales" / "parcialsw" / "exportar.xml"
    if not archivo.is_file():
        pytest.skip("El archivo original del segundo parcial no está en este equipo.")
    resultado = importar_desde_xmi(archivo.read_bytes(), archivo.name)
    assert resultado.total_clases == 4
    assert resultado.total_relaciones == 2
    assert any(r.get("clase_asociativa_id") for r in resultado.modelo["relaciones"])
    regenerado = importar_desde_xmi(exportar_a_xmi_ea(resultado.modelo, resultado.titulo).encode())
    assert (regenerado.total_clases, regenerado.total_relaciones) == (4, 2)


@pytest.mark.django_db
def test_preview_y_descarga_devuelven_xml_autorizado(client):
    usuario = get_user_model().objects.create_user(correo="xmi@example.test", nombre="Prueba", password="Prueba-XMI-2026")
    diagrama = diagramas_api.crear_diagrama_desde_modelo(usuario.id, "XMI prueba", {"clases": [{"id": "c1", "nombre": "Cliente"}]})
    client.force_login(usuario)
    vista = client.get(reverse("intercambio_xmi:preview", args=[diagrama["id"]]))
    assert vista.status_code == 200, vista.content
    descarga = client.get(reverse("intercambio_xmi:exportar", args=[diagrama["id"]]))
    assert descarga.status_code == 200 and ".xmi" in descarga["Content-Disposition"]
    assert descarga.content.startswith(b"\xef\xbb\xbf")
    xml1 = etree.fromstring(vista.json()["xmi"].encode())
    xml2 = etree.fromstring(descarga.content)
    assert xml1.xpath('//*[@xmi.id]/@xmi.id') == xml2.xpath('//*[@xmi.id]/@xmi.id')

    vista21 = client.get(reverse("intercambio_xmi:preview", args=[diagrama["id"]]) + "?formato=2.1")
    assert vista21.status_code == 200 and vista21.json()["formato"] == "2.1"
    descarga21 = client.get(reverse("intercambio_xmi:exportar", args=[diagrama["id"]]) + "?formato=2.1")
    assert descarga21.status_code == 200 and "_uml25.xmi" in descarga21["Content-Disposition"]
    assert descarga21.content.startswith(b"\xef\xbb\xbf")


def test_xmi_11_completo_metadatos_ea_y_dtd_oficial():
    modelo = _modelo_completo_uml25()
    xml = exportar_a_xmi_ea(modelo, "Tienda Electrodomésticos", diagrama_id="diag-ea-11")
    raiz = etree.fromstring(xml.encode("utf-8"))
    ns = {"UML": "omg.org/UML1.3"}

    # Metadatos críticos de EA para edición y renderizado visual
    assert raiz.xpath('//UML:Diagram/UML:ModelElement.taggedValue/UML:TaggedValue[@tag="type" and @value="Logical"]', namespaces=ns)
    assert raiz.xpath('//UML:Diagram/UML:ModelElement.taggedValue/UML:TaggedValue[@tag="EAStyle"]', namespaces=ns)
    assert raiz.xpath('//UML:Class[@name="ItemPedido"]/UML:ModelElement.taggedValue/UML:TaggedValue[@tag="ea_ntype" and @value="17"]', namespaces=ns)
    assert raiz.xpath('//UML:Association/UML:ModelElement.taggedValue/UML:TaggedValue[@tag="subtype" and @value="Strong"]', namespaces=ns)
    assert raiz.xpath('//UML:Association/UML:ModelElement.taggedValue/UML:TaggedValue[@tag="subtype" and @value="Weak"]', namespaces=ns)
    assert raiz.xpath('//UML:Association/UML:ModelElement.taggedValue/UML:TaggedValue[@tag="subtype" and @value="Class"]', namespaces=ns)
    assert raiz.xpath('//UML:Dependency/UML:ModelElement.taggedValue/UML:TaggedValue[@tag="ea_type" and @value="NoteLink"]', namespaces=ns)
    assert raiz.xpath('//UML:Class[@name="EstadoPedido"]/UML:ModelElement.stereotype/UML:Stereotype[@name="enumeration"]', namespaces=ns)

    # Validar contra UML_EA.DTD oficial de Sparx si EA Trial está instalado en el equipo
    dtd_path = Path(r"C:\Program Files (x86)\Sparx Systems\EA Trial\UML_EA.DTD")
    if dtd_path.is_file():
        dtd = etree.DTD(str(dtd_path))
        assert dtd.validate(raiz), str(dtd.error_log)

    # Round-trip con BOM UTF-8 preservando las 7 relaciones, roles, multiplicidades, enum y NoteLink
    res = importar_desde_xmi(b"\xef\xbb\xbf" + xml.encode("utf-8"), "tienda.xmi")
    assert (res.total_clases, res.total_relaciones, res.total_notas) == (7, 7, 1)
    assert sorted(r["tipo"] for r in res.modelo["relaciones"]) == [
        "agregacion", "asociacion", "composicion", "dependencia", "dirigida", "herencia", "realizacion",
    ]
    c_por_id = {c["id"]: c for c in res.modelo["clases"]}
    comp = next(r for r in res.modelo["relaciones"] if r["tipo"] == "composicion")
    assert (c_por_id[comp["origen_id"]]["nombre"], c_por_id[comp["destino_id"]]["nombre"]) == ("Cliente", "Pedido")
    assert (comp["multiplicidad_origen"], comp["multiplicidad_destino"]) == ("1", "0..*")
    assert (comp["rol_origen"], comp["rol_destino"]) == ("cliente", "pedidos")
    assert res.modelo["notas"][0]["conectada_a_id"] is not None
    assert "ñ" in res.modelo["notas"][0]["texto"]
    enum_cls = next(c for c in res.modelo["clases"] if c["nombre"] == "EstadoPedido")
    assert enum_cls["tipo_elemento"] == "enumeracion" and enum_cls["valores_enum"] == ["PENDIENTE", "PAGADO", "CANCELADO"]


def test_xmi_21_roundtrip_completo_y_ea_nativo_y_negativo():
    modelo = _modelo_completo_uml25()
    xml21 = exportar_a_xmi_21(modelo, "Tienda Electrodomésticos", diagrama_id="diag-ea-21")
    res = importar_desde_xmi(b"\xef\xbb\xbf" + xml21.encode("utf-8"), "tienda_uml25.xmi")
    assert (res.total_clases, res.total_relaciones, res.total_notas) == (7, 7, 1)
    assert res.modelo["metadatos"]["origen_importacion"] == "xmi_ea_2_1"
    assert sorted(r["tipo"] for r in res.modelo["relaciones"]) == [
        "agregacion", "asociacion", "composicion", "dependencia", "dirigida", "herencia", "realizacion",
    ]
    c_por_id = {c["id"]: c for c in res.modelo["clases"]}
    comp = next(r for r in res.modelo["relaciones"] if r["tipo"] == "composicion")
    assert (c_por_id[comp["origen_id"]]["nombre"], c_por_id[comp["destino_id"]]["nombre"]) == ("Cliente", "Pedido")
    assert any(r.get("clase_asociativa_id") for r in res.modelo["relaciones"])
    assert res.modelo["notas"][0]["conectada_a_id"] is not None

    # Simular un XMI 2.1 típico de Enterprise Architect 15/16 con eje Y negativo, EAJava_* y memberEnd en clase
    ea21_externo = """<?xml version="1.0" encoding="UTF-8"?>
    <xmi:XMI xmi:version="2.1" xmlns:uml="http://schema.omg.org/spec/UML/2.1" xmlns:xmi="http://schema.omg.org/spec/XMI/2.1">
      <uml:Model xmi:type="uml:Model" xmi:id="M1" name="EA_Model">
        <packagedElement xmi:type="uml:Package" xmi:id="P1" name="Electrodomesticos">
          <packagedElement xmi:type="uml:Class" xmi:id="C_VENTA" name="Venta">
            <ownedAttribute xmi:type="uml:Property" xmi:id="A_ID" name="id" visibility="private">
              <type xmi:idref="EAJava_int"/>
            </ownedAttribute>
            <ownedAttribute xmi:type="uml:Property" xmi:id="END_CUOTA" name="cuotas" type="C_CUOTA" association="ASSOC_VC">
              <lowerValue xmi:type="uml:LiteralInteger" value="1"/>
              <upperValue xmi:type="uml:LiteralUnlimitedNatural" value="-1"/>
            </ownedAttribute>
          </packagedElement>
          <packagedElement xmi:type="uml:Class" xmi:id="C_CUOTA" name="Cuota">
            <ownedAttribute xmi:type="uml:Property" xmi:id="A_MONTO" name="monto" visibility="private">
              <type xmi:type="uml:PrimitiveType" href="http://schema.omg.org/spec/UML/2.1/uml.xml#BigDecimal"/>
            </ownedAttribute>
          </packagedElement>
          <packagedElement xmi:type="uml:Association" xmi:id="ASSOC_VC" name="divide">
            <memberEnd xmi:idref="END_CUOTA"/>
            <memberEnd xmi:idref="END_VENTA"/>
            <ownedEnd xmi:type="uml:Property" xmi:id="END_VENTA" type="C_VENTA" aggregation="composite">
              <lowerValue xmi:type="uml:LiteralInteger" value="1"/>
              <upperValue xmi:type="uml:LiteralUnlimitedNatural" value="1"/>
            </ownedEnd>
          </packagedElement>
        </packagedElement>
      </uml:Model>
      <xmi:Extension extender="Enterprise Architect" extenderID="6.5">
        <diagrams>
          <diagram xmi:id="D1">
            <properties name="Ventas EA" type="Logical"/>
            <elements>
              <element geometry="Left=120;Top=-140;Right=320;Bottom=-280;" subject="C_VENTA"/>
            </elements>
          </diagram>
        </diagrams>
      </xmi:Extension>
    </xmi:XMI>"""
    res_ext = importar_desde_xmi(ea21_externo.encode("utf-8"), "ventas_ea.xmi")
    assert res_ext.titulo == "Electrodomesticos"
    assert (res_ext.total_clases, res_ext.total_relaciones) == (2, 1)
    venta = next(c for c in res_ext.modelo["clases"] if c["nombre"] == "Venta")
    assert (venta["x"], venta["y"], venta["ancho"], venta["alto"]) == (120.0, 140.0, 200.0, 140.0)
    assert len(venta["atributos"]) == 1 and venta["atributos"][0]["tipo"] == "Integer"
    rel = res_ext.modelo["relaciones"][0]
    assert rel["tipo"] == "composicion"
    assert (rel["multiplicidad_origen"], rel["multiplicidad_destino"]) == ("1", "1..*")
