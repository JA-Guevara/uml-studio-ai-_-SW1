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
