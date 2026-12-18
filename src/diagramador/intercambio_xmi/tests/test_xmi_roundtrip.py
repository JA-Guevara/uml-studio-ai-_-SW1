"""Intercambio de clases y relaciones, y rechazo explícito de DTD no confiable."""
import pytest

from diagramador.intercambio_xmi.domain.errores import XMIMalFormado
from diagramador.intercambio_xmi.infrastructure.xml_lxml import exportar_a_xmi_ea, importar_desde_xmi


def test_roundtrip_composicion_y_atributo():
    modelo = {"clases": [
        {"id": "pedido", "nombre": "Pedido", "tipo_elemento": "clase", "x": 100, "y": 200,
         "atributos": [{"nombre": "id", "tipo": "UUID", "es_clave_primaria": True}]},
        {"id": "detalle", "nombre": "Detalle", "tipo_elemento": "clase", "x": 400, "y": 200},
    ], "relaciones": [{"id": "r1", "origen_id": "pedido", "destino_id": "detalle", "tipo": "composicion",
                       "multiplicidad_origen": "1", "multiplicidad_destino": "0..*"}], "notas": []}
    xml = exportar_a_xmi_ea(modelo, "Ventas")
    resultado = importar_desde_xmi(xml.encode("utf-8"))
    assert resultado.total_clases == 2
    assert resultado.total_relaciones == 1
    clases = {c["nombre"]: c for c in resultado.modelo["clases"]}
    assert clases["Pedido"]["atributos"][0]["tipo"] == "UUID"
    assert clases["Pedido"]["atributos"][0]["es_clave_primaria"]
    rel = resultado.modelo["relaciones"][0]
    assert (rel["tipo"], rel["multiplicidad_origen"], rel["multiplicidad_destino"]) == ("composicion", "1", "0..*")


@pytest.mark.parametrize("archivo", [b"", b"<XMI>", b'<!DOCTYPE XMI [<!ENTITY dato SYSTEM "file:///no-leer">]><XMI>&dato;</XMI>'])
def test_rechaza_xml_invalido_o_entidades(archivo):
    with pytest.raises(XMIMalFormado):
        importar_desde_xmi(archivo)


def test_fusionar_modelos_xmi_conserva_clases_y_evita_duplicados():
    from diagramador.intercambio_xmi.domain.mapeo_uml_xmi import fusionar_modelos_xmi

    base = {
        "clases": [
            {"id": "c1", "nombre": "Cliente", "x": 80, "y": 80,
             "atributos": [{"nombre": "id", "tipo": "UUID"}]},
        ],
        "relaciones": [],
        "notas": [{"id": "n1", "texto": "Nota original", "x": 80, "y": 300}],
    }
    entrante = {
        "clases": [
            {"id": "x1", "nombre": "Cliente", "x": 80, "y": 80,
             "atributos": [{"nombre": "id", "tipo": "UUID"}, {"nombre": "correo", "tipo": "String"}]},
            {"id": "x2", "nombre": "Pedido", "x": 360, "y": 80,
             "atributos": [{"nombre": "total", "tipo": "BigDecimal"}]},
        ],
        "relaciones": [
            {"id": "r1", "origen_id": "x1", "destino_id": "x2", "tipo": "asociacion",
             "multiplicidad_origen": "1", "multiplicidad_destino": "0..*"},
        ],
        "notas": [{"id": "nx", "texto": "Nota original"}, {"id": "ny", "texto": "Nota nueva"}],
    }
    fusionado, stats = fusionar_modelos_xmi(base, entrante)
    assert stats["clases_nuevas"] == 1
    assert stats["clases_actualizadas"] == 1
    assert stats["relaciones_nuevas"] == 1
    assert stats["notas_nuevas"] == 1
    assert len(fusionado["clases"]) == 2
    cliente = next(c for c in fusionado["clases"] if c["nombre"] == "Cliente")
    assert {a["nombre"] for a in cliente["atributos"]} == {"id", "correo"}
    assert fusionado["relaciones"][0]["origen_id"] == "c1"
    # Re-fusionar el mismo XMI es idempotente y no duplica relaciones ni clases.
    fusionado2, stats2 = fusionar_modelos_xmi(fusionado, entrante)
    assert stats2["clases_nuevas"] == 0
    assert stats2["relaciones_nuevas"] == 0
    assert len(fusionado2["relaciones"]) == 1


def test_importa_eanotelink_xmi11_y_filtra_comentario_profile_ea15_xmi21():
    xmi11_ea = b"""<?xml version="1.0" encoding="UTF-8"?>
    <XMI xmi.version="1.1" xmlns:UML="omg.org/UML1.3">
      <XMI.content>
        <UML:Model name="EA Model" xmi.id="M1">
          <UML:Namespace.ownedElement>
            <UML:Package name="VentasEA" xmi.id="P1">
              <UML:Namespace.ownedElement>
                <UML:Class name="EntidadBase" xmi.id="C1" isAbstract="true">
                  <UML:Classifier.feature>
                    <UML:Attribute name="id" visibility="private">
                      <UML:ModelElement.taggedValue>
                        <UML:TaggedValue tag="type" value="UUID"/>
                      </UML:ModelElement.taggedValue>
                    </UML:Attribute>
                  </UML:Classifier.feature>
                </UML:Class>
                <UML:Comment xmi.id="N1">
                  <UML:ModelElement.taggedValue>
                    <UML:TaggedValue tag="documentation" value="Nota real de EA"/>
                  </UML:ModelElement.taggedValue>
                </UML:Comment>
              </UML:Namespace.ownedElement>
            </UML:Package>
          </UML:Namespace.ownedElement>
        </UML:Model>
      </XMI.content>
      <XMI.extensions xmi.extender="Enterprise Architect 2.5">
        <EANoteLink xmi.id="NL1" source="N1" target="C1"/>
      </XMI.extensions>
    </XMI>"""
    res11 = importar_desde_xmi(xmi11_ea, "ea11.xmi")
    assert res11.total_clases == 1 and res11.total_notas == 1
    assert res11.modelo["clases"][0]["tipo_elemento"] == "abstracta"
    assert res11.modelo["clases"][0]["atributos"][0]["es_clave_primaria"] is True
    assert res11.modelo["notas"][0]["conectada_a_id"] == res11.modelo["clases"][0]["id"]

    xmi21_ea = b"""<?xml version="1.0" encoding="UTF-8"?>
    <xmi:XMI xmi:version="2.1" xmlns:uml="http://schema.omg.org/spec/UML/2.1" xmlns:xmi="http://schema.omg.org/spec/XMI/2.1">
      <uml:Model xmi:type="uml:Model" xmi:id="M1" name="EA_Model">
        <packagedElement xmi:type="uml:Package" xmi:id="P1" name="VentasEA21">
          <ownedComment xmi:type="uml:Comment" xmi:id="N1" body="Nota real UML 2.1">
            <annotatedElement xmi:idref="C_VENTA"/>
          </ownedComment>
          <packagedElement xmi:type="uml:Class" xmi:id="C_CLI" name="Cliente"/>
          <packagedElement xmi:type="uml:Class" xmi:id="C_VENTA" name="Venta"/>
          <packagedElement xmi:type="uml:Association" xmi:id="A1" name="realiza">
            <memberEnd xmi:idref="E_DST"/>
            <memberEnd xmi:idref="E_SRC"/>
            <ownedEnd xmi:type="uml:Property" xmi:id="E_SRC" name="ventas" association="A1" aggregation="composite">
              <type xmi:idref="C_VENTA"/>
            </ownedEnd>
            <ownedEnd xmi:type="uml:Property" xmi:id="E_DST" name="cliente" association="A1">
              <type xmi:idref="C_CLI"/>
            </ownedEnd>
          </packagedElement>
        </packagedElement>
      </uml:Model>
      <xmi:Extension extender="Enterprise Architect" extenderID="6.5">
        <connectors>
          <connector xmi:idref="A1" name="realiza">
            <source xmi:idref="C_VENTA"><type multiplicity="0..*" aggregation="none"/></source>
            <target xmi:idref="C_CLI"><type multiplicity="1" aggregation="composite"/></target>
            <properties ea_type="Aggregation" subtype="Strong" direction="Source -&gt; Destination"/>
          </connector>
        </connectors>
        <profiles>
          <uml:Profile xmi:id="thecustomprofile" name="thecustomprofile">
            <ownedComment xmi:type="uml:Comment" xmi:id="comment01"><body> Version:1.0</body></ownedComment>
          </uml:Profile>
        </profiles>
      </xmi:Extension>
    </xmi:XMI>"""
    res21 = importar_desde_xmi(xmi21_ea, "ea21.xmi")
    assert res21.total_notas == 1
    assert res21.modelo["notas"][0]["texto"] == "Nota real UML 2.1"
    c_por_id = {c["id"]: c["nombre"] for c in res21.modelo["clases"]}
    assert c_por_id[res21.modelo["notas"][0]["conectada_a_id"]] == "Venta"
    rel = res21.modelo["relaciones"][0]
    assert rel["tipo"] == "composicion"
    assert (c_por_id[rel["origen_id"]], c_por_id[rel["destino_id"]]) == ("Cliente", "Venta")
