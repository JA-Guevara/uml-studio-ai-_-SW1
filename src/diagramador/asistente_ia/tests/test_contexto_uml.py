"""El proveedor debe recibir la semántica UML existente, no solo nombres."""

import json
from unittest.mock import patch

from diagramador.asistente_ia.domain.contratos import AccionPlanificada, ContextoConversacionIA
from diagramador.asistente_ia.domain.politica_acciones import (
    depurar_atributos_redundantes,
    filtrar_y_validar_acciones,
)
from diagramador.asistente_ia.infrastructure.proveedores._base import (
    construir_mensajes_ollama,
    construir_prompt_usuario,
    es_respuesta_evasiva_recuperable,
)
from diagramador.asistente_ia.infrastructure.proveedores.ollama import ProveedorOllama
from diagramador.asistente_ia.infrastructure.rag import construir_resumen_compacto_diagrama
from diagramador.diagramas import api as diagramas_api


def test_contexto_preserva_enumeraciones_pk_roles_y_especificaciones():
    modelo = {
        "clases": [
            {"id": "e", "nombre": "Estado", "tipo_elemento": "enumeracion", "valores_enum": ["ACTIVO", "INACTIVO"]},
            {"id": "c", "nombre": "Cuenta", "tipo_elemento": "clase",
             "atributos": [{"nombre": "id", "tipo": "UUID", "es_clave_primaria": True}],
             "metodos": [{"nombre": "cerrar", "especificacion": {"precondiciones": ["Saldo cero"]}}]},
        ],
        "relaciones": [{"origen_id": "c", "destino_id": "e", "tipo": "dependencia", "rol_destino": "estado"}],
        "notas": [{"texto": "No eliminar cuentas activas", "conectada_a_id": "c"}],
    }
    contexto = ContextoConversacionIA(
        diagrama_id="d", titulo_diagrama="Prueba", mensaje_usuario="Analiza", usuario_nombre="QA", modelo=modelo,
    )
    prompt = construir_prompt_usuario(contexto)
    clases = json.loads(next(linea for linea in prompt.splitlines() if linea.startswith("Clases actuales: ")).split(": ", 1)[1])
    assert clases[0]["valores_enum"] == ["ACTIVO", "INACTIVO"]
    assert clases[1]["atributos"][0]["es_clave_primaria"] is True
    assert clases[1]["metodos"][0]["especificacion"] == {"precondiciones": ["Saldo cero"]}
    relaciones = json.loads(next(linea for linea in prompt.splitlines() if linea.startswith("Relaciones actuales: ")).split(": ", 1)[1])
    assert relaciones[0]["origen"] == "Cuenta" and relaciones[0]["destino"] == "Estado"
    assert relaciones[0]["rol_destino"] == "estado"
    assert "No eliminar cuentas activas" in prompt


def test_contexto_declara_truncamiento():
    contexto = ContextoConversacionIA(
        diagrama_id="d", titulo_diagrama="Prueba", mensaje_usuario="Analiza", usuario_nombre="QA",
        modelo={"clases": [{"id": str(i), "nombre": f"Clase{i}"} for i in range(26)]},
    )
    assert "clases 25/26" in construir_prompt_usuario(contexto)


def test_mensajes_ollama_incluyen_modelo_vivo_aisladas_y_filtran_ecos_evasivos():
    modelo = {
        "clases": [
            {"id": "v", "nombre": "Venta", "tipo_elemento": "clase", "atributos": [{"nombre": "id", "tipo": "UUID", "es_clave_primaria": True}]},
            {"id": "c", "nombre": "Cuota", "tipo_elemento": "clase", "atributos": [{"nombre": "monto", "tipo": "BigDecimal", "requerido": True}]},
            {"id": "p", "nombre": "Producto", "tipo_elemento": "clase", "atributos": [{"nombre": "id", "tipo": "UUID", "es_clave_primaria": True}]},
        ],
        "relaciones": [
            {"id": "rel_vc", "origen_id": "v", "destino_id": "c", "tipo": "composicion", "multiplicidad_origen": "1", "multiplicidad_destino": "1..*"},
        ],
    }
    resumen = construir_resumen_compacto_diagrama("Ventas", modelo, validacion={"puntaje": 100, "hallazgos": []})
    assert "Venta" in resumen and "Cuota" in resumen and "composicion" in resumen
    assert "[rel_vc]" in resumen
    assert "CLASES SIN RELACIONES (aisladas): Producto" in resumen

    ctx = ContextoConversacionIA(
        diagrama_id="d1", titulo_diagrama="Ventas", mensaje_usuario="analiza el diagrama y relaciónala donde corresponda",
        usuario_nombre="Ana", canal="grupal", revision_diagrama=4, contexto_persistente=resumen,
        modelo=modelo,
        historial=[
            {"rol": "usuario", "autor_nombre": "Ana", "contenido": "@IA agrega clase Producto"},
            {
                "rol": "asistente", "autor_nombre": "Asistente IA", "contenido": "Creé Producto.",
                "estado_acciones": "aplicada",
                "acciones": [{"tipo": "crear_clase", "datos": {"nombre": "Producto"}}],
            },
            {"rol": "usuario", "autor_nombre": "Ana", "contenido": "podes relacionarla?"},
            {
                "rol": "asistente", "autor_nombre": "Asistente IA",
                "contenido": "Para conectar las relaciones necesitaría más detalles sobre cómo se relacionan las clases.",
                "acciones": [],
            },
        ],
        fragmentos_rag=[
            {"clave": "xmi-ea", "titulo": "Intercambio XMI", "contenido": "Enterprise Architect", "similitud": 0.63},
            {"clave": "uml-relaciones", "titulo": "Las 7 relaciones UML", "contenido": "Composición y agregación", "similitud": 0.60},
        ],
    )
    msgs = construir_mensajes_ollama(ctx)
    # 2 mensajes limpios: system fijo (KV-Cache) + user con el modelo vivo justo antes de la solicitud.
    assert [m["role"] for m in msgs] == ["system", "user"]
    cuerpo = msgs[1]["content"]
    assert "rev. 4" in cuerpo and "CLASES SIN RELACIONES (aisladas): Producto" in cuerpo
    assert "Cambio ya aplicado al lienzo: la clase «Producto»." in cuerpo
    assert "podes relacionarla?" in cuerpo
    # Ecos evasivos previos se filtran para no encerrar al modelo 3B en un bucle de negativas.
    assert "necesitaría más detalles" not in cuerpo
    # RAG ajeno (XMI) se descarta; la pista de foco guía hacia la clase aislada Producto.
    assert "Enterprise Architect" not in cuerpo
    assert "FOCO DEL DIAGRAMA: La clase «Producto» está aislada" in cuerpo

    # En consultas conceptuales sí se inyecta el fragmento RAG pertinente (y se filtra XMI).
    ctx_tutor = ctx.model_copy(update={"mensaje_usuario": "Explícame composición vs agregación UML"})
    cuerpo_tutor = construir_mensajes_ollama(ctx_tutor)[1]["content"]
    assert "Las 7 relaciones UML" in cuerpo_tutor
    assert "Enterprise Architect" not in cuerpo_tutor


def test_politica_normaliza_tildes_multiplicidades_alias_y_eliminar_relacion():
    modelo = {
        "clases": [
            {"id": "c1", "nombre": "Venta", "tipo_elemento": "clase", "atributos": []},
            {"id": "c2", "nombre": "Transacción", "tipo_elemento": "clase", "atributos": []},
            {"id": "c3", "nombre": "Producto", "tipo_elemento": "clase", "atributos": []},
        ],
        "relaciones": [
            {"id": "rel_vt", "origen_id": "c1", "destino_id": "c2", "tipo": "asociacion", "multiplicidad_origen": "1", "multiplicidad_destino": "1"},
        ],
        "notas": [],
    }
    acciones = [
        AccionPlanificada(
            tipo="crear_relacion",
            datos={
                "source": "venta",
                "target": "producto",
                "tipo": "Composición",
                "cardinalidad_origen": "1..1",
                "cardinalidad_destino": "1..N",
                "label": "incluye",
            },
        ),
        AccionPlanificada(
            tipo="actualizar_relacion",
            datos={
                "relacion_id": "Venta --asociacion--> Transaccion",
                "origen": "Venta",
                "destino": "Transaccion",
                "tipo_relacion": "Agregación",
            },
        ),
        AccionPlanificada(
            tipo="eliminar_relacion",
            datos={"origen": "Venta", "destino": "Transaccion"},
        ),
    ]
    validas, adv = filtrar_y_validar_acciones(acciones, modelo)
    assert not adv and len(validas) == 3
    assert validas[0].datos["origen"] == "Venta"
    assert validas[0].datos["destino"] == "Producto"
    assert validas[0].datos["tipo_relacion"] == "composicion"
    assert validas[0].datos["multiplicidad_origen"] == "1"
    assert validas[0].datos["multiplicidad_destino"] == "1..*"
    assert validas[1].datos["destino"] == "Transacción"
    assert validas[1].datos["tipo_relacion"] == "agregacion"
    assert validas[1].datos["relacion_id"] == ""

    nuevo, _ = diagramas_api.previsualizar_operaciones(modelo, [a.a_operacion_diagrama() for a in validas])
    assert len(nuevo["relaciones"]) == 1
    assert nuevo["relaciones"][0]["tipo"] == "composicion"


def test_ollama_reintenta_una_vez_ante_respuesta_evasiva():
    modelo = {
        "clases": [
            {"id": "v", "nombre": "Venta", "atributos": []},
            {"id": "p", "nombre": "Producto", "atributos": []},
        ],
        "relaciones": [],
    }
    ctx = ContextoConversacionIA(
        diagrama_id="d1", titulo_diagrama="Ventas",
        mensaje_usuario="analiza el diagrama y relaciónala donde corresponda",
        usuario_nombre="Ana", modelo=modelo,
    )

    respuestas = [
        json.dumps({
            "modo": "message",
            "respuesta": "Necesitaría más detalles sobre cómo se relacionan las clases.",
            "acciones": [],
        }),
        json.dumps({
            "modo": "ops",
            "respuesta": "Propongo asociar Venta con Producto.",
            "acciones": [{
                "tipo": "crear_relacion",
                "explicacion": "Asociar Venta con Producto",
                "datos": {"origen": "Venta", "destino": "Producto", "tipo_relacion": "asociacion", "multiplicidad_origen": "0..*", "multiplicidad_destino": "1..*"},
            }],
        }),
    ]
    llamadas = {"n": 0}

    class RespFalsa:
        status_code = 200

        def __init__(self, contenido):
            self._contenido = contenido

        def json(self):
            return {"message": {"content": self._contenido}}

    def fake_post(self, url, json=None, **kwargs):
        idx = llamadas["n"]
        llamadas["n"] += 1
        return RespFalsa(respuestas[idx])

    prov = ProveedorOllama()
    with (
        patch.object(prov, "listar_modelos", return_value=["qwen2.5-coder:3b"]),
        patch("httpx.Client.post", fake_post),
    ):
        res = prov.generar_respuesta(ctx)
    assert llamadas["n"] == 2
    assert res.modo == "ops"
    assert len(res.acciones) == 1
    assert res.acciones[0].datos["destino"] == "Producto"


def test_clases_en_blanco_foco_atributos_y_depuracion_duplicados():
    from diagramador.asistente_ia.domain.contratos import ResultadoIA

    modelo = {
        "clases": [
            {"id": "c1", "nombre": "Producto", "tipo_elemento": "clase",
             "atributos": [{"nombre": "id", "tipo": "UUID", "es_clave_primaria": True}, {"nombre": "nombre", "tipo": "String"}]},
            {"id": "c2", "nombre": "Cliente", "tipo_elemento": "clase",
             "atributos": [{"nombre": "ci", "tipo": "String"}]},
            {"id": "c3", "nombre": "Inventario", "tipo_elemento": "clase", "atributos": []},
        ],
        "relaciones": [],
        "notas": [],
    }
    resumen = construir_resumen_compacto_diagrama("Ventas", modelo, validacion={"puntaje": 86, "hallazgos": []})
    assert "Inventario [clase] | attrs: (NINGUNO - clase vacía)" in resumen
    assert "CLASES SIN ATRIBUTOS (en blanco): Inventario" in resumen
    assert "CLASES SIN CLAVE PRIMARIA (sin id PK): Cliente" in resumen

    ctx_inv = ContextoConversacionIA(
        diagrama_id="d1", titulo_diagrama="Ventas",
        mensaje_usuario="dale atributos segun lo que corresponda a la tabla inventario",
        usuario_nombre="Ana", modelo=modelo, contexto_persistente=resumen,
    )
    msg_inv = construir_mensajes_ollama(ctx_inv)[1]["content"]
    assert "La clase «Inventario» está VACÍA (tiene 0 atributos actualmente)" in msg_inv

    ctx_blanco = ctx_inv.model_copy(update={"mensaje_usuario": "estan en blanco revisalos por favor"})
    msg_blanco = construir_mensajes_ollama(ctx_blanco)[1]["content"]
    assert "Las ÚNICAS clases en blanco (0 atributos) del modelo actual son: [Inventario]" in msg_blanco

    # Respuesta truncada en ':' con acciones vacías dispara reintento correctivo.
    resp_hueca = ResultadoIA(modo="message", respuesta="La clase 'Inventario' ya tiene los siguientes atributos:", acciones=[])
    assert es_respuesta_evasiva_recuperable(resp_hueca, ctx_inv) is True

    # Depuración en lote multi-acción: omite Producto.id (ya existente) pero conserva Inventario.id y stock.
    lote = [
        AccionPlanificada(tipo="agregar_atributo", datos={"clase": "Inventario", "nombre": "id", "tipo": "UUID", "es_clave_primaria": True}),
        AccionPlanificada(tipo="agregar_atributo", datos={"clase": "Producto", "nombre": "id", "tipo": "UUID", "es_clave_primaria": True}),
        AccionPlanificada(tipo="agregar_atributo", datos={"clase": "Inventario", "nombre": "stock", "tipo": "Integer"}),
    ]
    validas, adv = filtrar_y_validar_acciones(lote, modelo)
    assert not adv
    depuradas = depurar_atributos_redundantes(validas, modelo)
    assert [(a.datos["clase"], a.datos["nombre"]) for a in depuradas] == [("Inventario", "id"), ("Inventario", "stock")]
    nuevo, _ = diagramas_api.previsualizar_operaciones(modelo, [a.a_operacion_diagrama() for a in depuradas])
    inv = next(c for c in nuevo["clases"] if c["nombre"] == "Inventario")
    assert [a["nombre"] for a in inv["atributos"]] == ["id", "stock"]


def test_expandir_acciones_crudas_desagrupa_datos_en_lista_y_atributos_agrupados():
    from diagramador.asistente_ia.infrastructure.proveedores._base import parsear_json_resultado_ia

    crudo = json.dumps({
        "modo": "ops",
        "respuesta": "Agregué atributos a Inventario.",
        "acciones": [
            {
                "tipo": "agregar_atributo",
                "explicación": "Atributos de Inventario",
                "datos": [
                    {"clase": "Inventario", "nombre": "id", "tipo": "UUID", "es_clave_primaria": True},
                    {"clase": "Inventario", "nombre": "cantidad", "tipo": "Integer"},
                ],
            },
            {
                "tipo": "agregar_atributo",
                "datos": {
                    "clase": "Inventario",
                    "atributos": [{"nombre": "ubicacion", "tipo": "String"}],
                },
            },
        ],
    })
    res = parsear_json_resultado_ia(crudo, "ollama:qwen2.5-coder:3b")
    assert [(a.datos["clase"], a.datos["nombre"]) for a in res.acciones] == [
        ("Inventario", "id"),
        ("Inventario", "cantidad"),
        ("Inventario", "ubicacion"),
    ]
    assert res.acciones[0].explicacion == "Atributos de Inventario"

