"""Contrato de intercambio comprobable contra el formato de referencia del parcial."""
from pathlib import Path
import re

from lxml import etree
import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from diagramador.diagramas import api as diagramas_api
from diagramador.intercambio_xmi.infrastructure.xml_lxml import exportar_a_xmi_ea, importar_desde_xmi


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
    xml1 = etree.fromstring(vista.json()["xmi"].encode())
    xml2 = etree.fromstring(descarga.content)
    assert xml1.xpath('//*[@xmi.id]/@xmi.id') == xml2.xpath('//*[@xmi.id]/@xmi.id')
