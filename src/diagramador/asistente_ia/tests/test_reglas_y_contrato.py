"""Regresiones del lenguaje natural, tutor y contrato de aplicación IA/UML."""
import pytest

from diagramador.asistente_ia.domain.contratos import AccionPlanificada, ContextoConversacionIA
from diagramador.asistente_ia.domain.reglas import parsear_comandos_deterministas
from diagramador.asistente_ia.infrastructure.proveedores.reglas import ProveedorReglas
from diagramador.asistente_ia.infrastructure.proveedores._base import parsear_json_resultado_ia
from diagramador.diagramas import api as diagramas_api


def modelo():
    return {"clases": [
        {"id": "cls1", "nombre": "Cliente", "atributos": []},
        {"id": "cls2", "nombre": "Pedido", "atributos": []},
        {"id": "cls3", "nombre": "Detalle", "atributos": []},
        {"id": "cls4", "nombre": "Especialidad", "atributos": []},
    ], "relaciones": [], "notas": []}


@pytest.mark.parametrize(("frase", "nombre", "tipo"), [
    ("Agrega el atributo direccion de tipo String a Cliente", "direccion", "String"),
    ("Agrega el atributo dirección de tipo String a Cliente", "direccion", "String"),
    ("Agrega atributo especialidad a Cliente", "especialidad", "String"),
    ("Agrega atributo fecha de nacimiento a Cliente", "fechaNacimiento", "LocalDate"),
    ("Agrega atributo total: BigDecimal a Cliente", "total", "BigDecimal"),
    ("Agrega atributo sueldo decimal a Cliente", "sueldo", "BigDecimal"),
    ("Agrega sueldo de tipo BigDecimal a Cliente", "sueldo", "BigDecimal"),
    ("Agrega atributo esActivo a Cliente", "esActivo", "Boolean"),
    ("Agrega atributo especialidad: Especialidad a Cliente", "especialidad", "Especialidad"),
])
def test_atributo_lenguaje_natural_preserva_el_tipo(frase, nombre, tipo):
    acciones = parsear_comandos_deterministas(frase, modelo())
    assert len(acciones) == 1
    assert acciones[0].datos["nombre"] == nombre
    assert acciones[0].datos["tipo"] == tipo
    nuevo, _ = diagramas_api.previsualizar_operaciones(modelo(), [acciones[0].a_operacion_diagrama()])
    assert nuevo["clases"][0]["atributos"][0]["nombre"] == nombre
    assert nuevo["clases"][0]["atributos"][0]["tipo"] == tipo


@pytest.mark.parametrize(("frase", "destino", "tipo", "multiplicidad"), [
    ("Cliente tiene muchos Pedidos", "Pedido", "asociacion", "0..*"),
    ("Pedido se compone de muchos Detalles", "Detalle", "composicion", "0..*"),
    ("Pedido se compone de un Detalle", "Detalle", "composicion", "1"),
    ("Cliente tiene al menos un Pedido", "Pedido", "asociacion", "1..*"),
    ("Cliente tiene varias Especialidades", "Especialidad", "asociacion", "0..*"),
])
def test_relacion_natural_resuelve_clase_y_multiplicidad(frase, destino, tipo, multiplicidad):
    accion, = parsear_comandos_deterministas(frase, modelo())
    assert accion.datos["destino"] == destino
    assert accion.datos["tipo_relacion"] == tipo
    assert accion.datos["multiplicidad_destino"] == multiplicidad
    nuevo, _ = diagramas_api.previsualizar_operaciones(modelo(), [accion.a_operacion_diagrama()])
    assert nuevo["relaciones"][0]["tipo"] == tipo


def test_metodo_con_parametros_y_eliminar_atributo():
    m = modelo()
    m["clases"][0]["atributos"] = [{"nombre": "direccion", "tipo": "String"}]
    acciones = parsear_comandos_deterministas(
        "Agrega un método calcularTotal(cantidad: Integer, precio: BigDecimal): BigDecimal a Cliente", m
    )
    assert acciones[0].datos["parametros"] == [
        {"nombre": "cantidad", "tipo": "Integer"}, {"nombre": "precio", "tipo": "BigDecimal"},
    ]
    acciones += parsear_comandos_deterministas("Borra el atributo direccion de Cliente", m)
    nuevo, _ = diagramas_api.previsualizar_operaciones(m, [a.a_operacion_diagrama() for a in acciones])
    assert not nuevo["clases"][0]["atributos"]
    assert nuevo["clases"][0]["metodos"][0]["tipo_retorno"] == "BigDecimal"


@pytest.mark.parametrize("frase", [
    "Agrega el método calcular que retorna Double a Cliente",
    "Agrega el método calcular a Cliente que retorna Double",
])
def test_metodo_retorno_natural(frase):
    accion, = parsear_comandos_deterministas(frase, modelo())
    assert accion.datos["tipo_retorno"] == "Double"
    nuevo, _ = diagramas_api.previsualizar_operaciones(modelo(), [accion.a_operacion_diagrama()])
    assert nuevo["clases"][0]["metodos"][0]["tipo_retorno"] == "Double"


@pytest.mark.parametrize("frase, tipo", [
    ("Relaciona Cliente con Pedido muchos a muchos", "asociacion"),
    ("Cliente se relaciona con Pedido de muchos a muchos", "asociacion"),
    ("Cliente depende de Pedido", "dependencia"),
    ("Haz que Cliente herede de Pedido", "herencia"),
])
def test_relaciones_adicionales(frase, tipo):
    accion, = parsear_comandos_deterministas(frase, modelo())
    assert accion.datos["tipo_relacion"] == tipo
    assert accion.datos["origen"] == "Cliente" and accion.datos["destino"] == "Pedido"
    if tipo == "asociacion":
        assert accion.datos["multiplicidad_origen"] == accion.datos["multiplicidad_destino"] == "0..*"
    nuevo, _ = diagramas_api.previsualizar_operaciones(modelo(), [accion.a_operacion_diagrama()])
    assert nuevo["relaciones"][0]["tipo"] == tipo


def test_crear_y_heredar_en_misma_instruccion():
    acciones = parsear_comandos_deterministas("Crea Persona y haz que Cliente herede de Persona", modelo())
    assert [a.tipo for a in acciones] == ["crear_clase", "crear_relacion"]
    nuevo, _ = diagramas_api.previsualizar_operaciones(modelo(), [a.a_operacion_diagrama() for a in acciones])
    persona = next(c for c in nuevo["clases"] if c["nombre"] == "Persona")
    assert nuevo["relaciones"][0]["destino_id"] == persona["id"]


def test_ordenes_compuestas_independientes_conservan_todas_las_acciones():
    acciones = parsear_comandos_deterministas("Crea Persona y agrega atributo sueldo decimal a Persona y agrega atributo nombre String a Persona", modelo())
    assert [a.tipo for a in acciones] == ["crear_clase", "agregar_atributo", "agregar_atributo"]
    nuevo, _ = diagramas_api.previsualizar_operaciones(modelo(), [a.a_operacion_diagrama() for a in acciones])
    persona = next(c for c in nuevo["clases"] if c["nombre"] == "Persona")
    assert {a["nombre"]: a["tipo"] for a in persona["atributos"]}["sueldo"] == "BigDecimal"
    assert parsear_comandos_deterministas("Crea Persona y agrega no entiendo", modelo()) == []


def test_relacion_duplicada_no_se_propone_dos_veces():
    accion, = parsear_comandos_deterministas("Cliente tiene muchos Pedidos", modelo())
    operacion = accion.a_operacion_diagrama()
    nuevo, _ = diagramas_api.previsualizar_operaciones(modelo(), [operacion])
    with pytest.raises(diagramas_api.ErrorDiagramas):
        diagramas_api.previsualizar_operaciones(nuevo, [operacion])


def test_renombrar_y_nota_se_aplican():
    acciones = [AccionPlanificada(tipo="renombrar_clase", datos={"actual": "Cliente", "nuevo": "Comprador"}),
                AccionPlanificada(tipo="agregar_nota", datos={"texto": "Revisar"})]
    nuevo, _ = diagramas_api.previsualizar_operaciones(modelo(), [a.a_operacion_diagrama() for a in acciones])
    assert nuevo["clases"][0]["nombre"] == "Comprador"
    assert nuevo["notas"][0]["texto"] == "Revisar"


def test_no_acepta_lote_parcial():
    m = modelo()
    acciones = [AccionPlanificada(tipo="agregar_nota", datos={"texto": "No aplicada"}),
                AccionPlanificada(tipo="agregar_atributo", datos={"clase": "Inexistente", "nombre": "dato", "tipo": "String"})]
    with pytest.raises(diagramas_api.ErrorDiagramas):
        diagramas_api.previsualizar_operaciones(m, [a.a_operacion_diagrama() for a in acciones])
    assert not m["notas"]


def test_tutor_sin_rag_no_propone_cambios():
    resultado = ProveedorReglas().generar_respuesta(ContextoConversacionIA(
        diagrama_id="demo", titulo_diagrama="Prueba", usuario_nombre="Ana",
        mensaje_usuario="Explícame la diferencia entre composición y agregación", modelo=modelo(),
    ))
    assert resultado.modo == "message"
    assert not resultado.acciones
    assert "rombo vacío" in resultado.respuesta and "rombo lleno" in resultado.respuesta


def test_borrar_metodo_y_proteger_sobrecargas():
    m = modelo()
    m["clases"][0]["metodos"] = [{"nombre": "calcular", "tipo_retorno": "Integer"}]
    accion, = parsear_comandos_deterministas("Borra el método calcular() de Cliente", m)
    nuevo, _ = diagramas_api.previsualizar_operaciones(m, [accion.a_operacion_diagrama()])
    assert not nuevo["clases"][0]["metodos"]
    m["clases"][0]["metodos"].append({"nombre": "calcular", "parametros": [{"nombre": "cantidad", "tipo": "Integer"}]})
    with pytest.raises(diagramas_api.ErrorDiagramas):
        diagramas_api.previsualizar_operaciones(m, [accion.a_operacion_diagrama()])


def test_respuesta_llm_malformada_no_descarta_acciones_en_silencio():
    with pytest.raises(ValueError):
        parsear_json_resultado_ia('{"modo":"ops","respuesta":"Prueba","acciones":[{"tipo":"agregar_nota","datos":{"texto":"válida"}},null]}', "prueba")


@pytest.mark.parametrize(("frase", "clase", "tipo_el"), [
    ("Quiero una clase Factura con numero Integer y total BigDecimal", "Factura", "clase"),
    ("Necesito una interfaz Pagable", "Pagable", "interfaz"),
])
def test_crear_clase_con_quiero_o_necesito(frase, clase, tipo_el):
    resultado = ProveedorReglas().generar_respuesta(ContextoConversacionIA(
        diagrama_id="demo", titulo_diagrama="Ventas", usuario_nombre="Ana",
        mensaje_usuario=frase, modelo=modelo(),
    ))
    assert resultado.modo == "ops"
    assert resultado.acciones[0].tipo == "crear_clase"
    assert resultado.acciones[0].datos["nombre"] == clase
    assert resultado.acciones[0].datos["tipo_elemento"] == tipo_el


def test_agregar_a_clase_antes_de_metodo_o_atributo():
    acc_met = parsear_comandos_deterministas(
        "Agrega a Cliente el método aplicarDescuento(porcentaje: Double): BigDecimal", modelo()
    )
    assert len(acc_met) == 1
    assert acc_met[0].tipo == "agregar_metodo"
    assert acc_met[0].datos["clase"] == "Cliente"
    assert acc_met[0].datos["nombre"] == "aplicarDescuento"
    assert acc_met[0].datos["tipo_retorno"] == "BigDecimal"

    acc_atr = parsear_comandos_deterministas("Agrega a Cliente el atributo ruc: String", modelo())
    assert len(acc_atr) == 1
    assert acc_atr[0].tipo == "agregar_atributo"
    assert acc_atr[0].datos["clase"] == "Cliente"
    assert acc_atr[0].datos["nombre"] == "ruc"


def test_relacion_duplicada_bloqueada_aunque_cambie_etiqueta_o_multiplicidad():
    ventas = {
        "clases": [
            {"id": "cls_cliente", "nombre": "Cliente", "tipo_elemento": "clase", "atributos": []},
            {"id": "cls_pedido", "nombre": "Pedido", "tipo_elemento": "clase", "atributos": []},
            {"id": "cls_estado", "nombre": "EstadoPedido", "tipo_elemento": "enumeracion", "valores_enum": ["BORRADOR"]},
        ],
        "relaciones": [
            {"id": "r1", "origen_id": "cls_cliente", "destino_id": "cls_pedido", "tipo": "asociacion",
             "etiqueta": "realiza", "multiplicidad_origen": "1", "multiplicidad_destino": "0..*"},
            {"id": "r2", "origen_id": "cls_pedido", "destino_id": "cls_estado", "tipo": "dependencia",
             "etiqueta": "usa"},
        ],
        "notas": [],
    }
    for frase in ("Pedido depende de EstadoPedido", "Cliente tiene muchos Pedidos"):
        accion, = parsear_comandos_deterministas(frase, ventas)
        with pytest.raises(diagramas_api.ErrorDiagramas, match="Ya existe una relación"):
            diagramas_api.previsualizar_operaciones(ventas, [accion.a_operacion_diagrama()])


def test_normalizacion_tipos_genericos_vision_uml():
    from diagramador.asistente_ia.domain.contratos import AccionPlanificada
    from diagramador.asistente_ia.domain.politica_acciones import filtrar_y_validar_acciones

    acciones = [
        AccionPlanificada(
            tipo="crear_clase",
            datos={
                "nombre": "Calefactor",
                "atributos": [{"nombre": "Temperatura", "tipo": "Number", "visibilidad": "+"}],
                "metodos": [
                    {
                        "nombre": "FijarTemperatura",
                        "tipo_retorno": "Void",
                        "visibilidad": "+",
                        "parametros": [{"nombre": "valor", "tipo": "Number"}],
                    }
                ],
            },
        )
    ]
    validas, avisos = filtrar_y_validar_acciones(acciones, {"clases": [], "relaciones": [], "notas": []})
    assert not avisos and len(validas) == 1
    datos = validas[0].datos
    assert datos["atributos"][0]["tipo"] == "Double"
    assert datos["metodos"][0]["tipo_retorno"] == "void"
    assert datos["metodos"][0]["parametros"][0]["tipo"] == "Double"
