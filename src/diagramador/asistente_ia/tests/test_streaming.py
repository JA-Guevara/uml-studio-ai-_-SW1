"""Regresiones de transporte real, vista preliminar y cancelación sin proveedores externos."""
import json

import pytest

from diagramador.asistente_ia.contenedor import ProveedorEnCadena
from diagramador.asistente_ia.domain.contratos import ContextoConversacionIA, ResultadoIA
from diagramador.asistente_ia.domain.errores import ConsultaIACancelada, ProveedorIANoDisponible
from diagramador.asistente_ia.infrastructure.proveedores.streaming import (
    acumular_respuesta,
    fragmentos_compatible,
    fragmentos_gemini,
    fragmentos_ollama,
    previsualizar_respuesta,
)


def contexto():
    return ContextoConversacionIA(diagrama_id="d", titulo_diagrama="Prueba", mensaje_usuario="Hola", usuario_nombre="Ana")


def test_previsualizacion_solo_respuesta_raiz_y_escapes():
    prefijo = '{"modo":"ops","acciones":[{"datos":{"respuesta":"NO MOSTRAR"}}],"respuesta":"Hola \\"'
    assert previsualizar_respuesta(prefijo) == 'Hola "'
    assert previsualizar_respuesta('{"modo":"message","respuesta":"Línea\\nA\\u00') == 'Línea\nA'
    assert previsualizar_respuesta('{"acciones":[{"respuesta":"privada"}') == ""
    assert previsualizar_respuesta('{"respuesta":"Completa","acciones":[') == "Completa"


def test_ollama_ndjson_hasta_done_y_sin_thinking():
    mensajes = [json.dumps({"message": {"thinking": "oculto", "content": '{"respuesta":"Ho'}, "done": False}),
                json.dumps({"message": {"content": 'la","modo":"message","acciones":[]}'}, "done": True, "done_reason": "stop"})]
    eventos = []
    resultado = acumular_respuesta(fragmentos_ollama(mensajes), "ollama:prueba", eventos.append)
    assert resultado.respuesta == "Hola"
    assert eventos[-1]["texto"] == "Hola" and eventos[-1]["fragmentos"] == 2
    assert "oculto" not in str(eventos)


def test_sse_compatible_con_finalizacion_y_usage():
    delta = {"choices": [{"delta": {"content": '{"respuesta":"Listo","acciones":[]}'}, "finish_reason": None}]}
    stop = {"choices": [{"delta": {}, "finish_reason": "stop"}]}
    lineas = [f"data: {json.dumps(delta)}", "", f"data: {json.dumps(stop)}", "", 'data: {"choices":[]}', "", "data: [DONE]", ""]
    resultado = acumular_respuesta(fragmentos_compatible(lineas), "compatible", lambda _: None)
    assert resultado.respuesta == "Listo"


def test_gemini_sse_descarta_pensamiento_y_valida_stop():
    candidato = {"candidates": [{"content": {"parts": [{"thought": True, "text": "oculto"},
                                                         {"text": '{"respuesta":"UML","acciones":[]}'}]},
                                  "finishReason": "STOP"}]}
    resultado = acumular_respuesta(fragmentos_gemini([f"data: {json.dumps(candidato)}", ""]), "gemini", lambda _: None)
    assert resultado.respuesta == "UML"


@pytest.mark.parametrize("lineas", [
    ['{"message":{"content":"{\\"respuesta\\":\\"Hola\\"}"},"done":false}'],
    ['{"message":{"content":"{\\"respuesta\\":\\"Hola\\"}"},"done":true,"done_reason":"length"}'],
])
def test_flujo_interrumpido_o_cortado_no_devuelve_resultado(lineas):
    with pytest.raises(ValueError):
        acumular_respuesta(fragmentos_ollama(lineas), "ollama", lambda _: None)


def test_json_final_incompleto_o_con_basura_no_se_acepta():
    for raw in ('{"respuesta":"Hola"', '{"respuesta":"Hola"} sobran datos'):
        with pytest.raises(ValueError):
            acumular_respuesta([raw], "prueba", lambda _: None)


def test_cancelar_durante_fragmento_interrumpe_acumulacion():
    def cancelar(_):
        raise ConsultaIACancelada("Cancelado")

    with pytest.raises(ConsultaIACancelada):
        acumular_respuesta(['{"respuesta":"Inicio', '"}'], "prueba", cancelar)


def test_cadena_reinicia_borrador_si_falla_stream_y_usa_respuesta_completa():
    class Motor:
        nombre = "prueba"

        def disponible(self):
            return True

        def generar_respuesta_stream(self, contexto, emitir):
            emitir({"evento": "fragmento", "texto": "Respuesta provisional"})
            raise ProveedorIANoDisponible("Cortado")

        def generar_respuesta(self, contexto):
            return ResultadoIA(respuesta="Respuesta final")

    eventos = []
    respuesta = ProveedorEnCadena([Motor()]).generar_respuesta_stream(contexto(), eventos.append)
    assert respuesta.respuesta == "Respuesta final"
    assert [e["evento"] for e in eventos] == ["reinicio", "fragmento", "reinicio"]


def test_cadena_no_cambia_de_proveedor_al_cancelar():
    class Motor:
        nombre = "prueba"

        def disponible(self):
            return True

        def generar_respuesta_stream(self, contexto, emitir):
            raise ConsultaIACancelada("Cancelado")

        def generar_respuesta(self, contexto):
            pytest.fail("No se debe pedir otra respuesta tras cancelar")

    with pytest.raises(ConsultaIACancelada):
        ProveedorEnCadena([Motor()]).generar_respuesta_stream(contexto(), lambda _: None)
