"""Regresiones de transcripción, transporte local y rechazo sin inventar UML."""
import json
from unittest.mock import MagicMock, patch

import httpx
import pytest
from django.test import override_settings

from diagramador.asistente_ia.domain.errores import ImagenInvalida
from diagramador.asistente_ia.domain.vision_uml import TranscripcionUML, convertir_transcripcion
from diagramador.asistente_ia.infrastructure.vision.heuristica import ExtractorVisionHeuristico
from diagramador.asistente_ia.infrastructure.vision.ollama_vision import ExtractorVisionMultimodal, preparar_imagen


def transcripcion_mano():
    # Referencia semántica del caso de examen, sin almacenar la imagen ni datos personales.
    nombres = {
        "Venta": ["Id", "Monto total", "fecha_venta", "Estado"],
        "Cuota": ["Nro Cuota", "Fecha_Ven", "Monto", "fecha"],
        "Cliente": ["CI", "Nombre", "Telefono"],
        "EstadoVenta": ["ID", "Nombre"],
        "Transaccion": ["ID", "fecha", "Tipo"],
        "Adelanto": ["ID", "monto", "fecha"],
    }
    aristas = [("Venta", "Cuota", "1", "1..N"), ("Venta", "Cliente", "1", "1"),
               ("Venta", "EstadoVenta", "1..1", "1..1"), ("Venta", "Transaccion", "1", "1..1"),
               ("Transaccion", "Adelanto", "1..1", "1..1")]
    return {"clases": [{"nombre": c, "atributos": [{"nombre": a} for a in atributos]} for c, atributos in nombres.items()],
            "relaciones": [{"origen": o, "destino": d, "multiplicidad_origen": mo, "multiplicidad_destino": md} for o, d, mo, md in aristas],
            "dudas": ["Tipo de atributo Estado no escrito."]}


def test_transcripcion_mano_conserva_clases_atributos_y_conexiones():
    foto = TranscripcionUML.model_validate(transcripcion_mano())
    resultado = convertir_transcripcion(foto, "prueba", {})
    clases = [a.datos for a in resultado.acciones if a.tipo == "crear_clase"]
    relaciones = [a.datos for a in resultado.acciones if a.tipo == "crear_relacion"]
    assert len(clases) == 6 and len(relaciones) == 5
    assert sum(len(c["atributos"]) for c in clases) == 19
    assert all(not c["metodos"] for c in clases)
    assert clases[0]["atributos"][1]["tipo"] == "BigDecimal"
    assert clases[2]["atributos"][0]["tipo"] == "String"
    assert not any(a["es_clave_primaria"] for c in clases for a in c["atributos"])
    assert relaciones[0]["multiplicidad_destino"] == "1..*"
    assert "Tipos inferidos" in resultado.respuesta and "Detalles por revisar" in resultado.respuesta


def test_no_se_inventan_clases_si_falta_un_extremo_o_no_hay_lectura():
    datos = transcripcion_mano()
    datos["relaciones"].append({"origen": "Venta", "destino": "Inexistente"})
    resultado = convertir_transcripcion(TranscripcionUML.model_validate(datos), "prueba", {})
    assert len(resultado.acciones) == 11
    assert "Conexión sin caja identificada" in resultado.respuesta
    with pytest.raises(ImagenInvalida):
        convertir_transcripcion(TranscripcionUML(clases=[], relaciones=[]), "prueba", {})
    with pytest.raises(ImagenInvalida):
        ExtractorVisionHeuristico().extraer_desde_imagen(b"foto", "image/jpeg", {})
    with pytest.raises(ImagenInvalida):
        preparar_imagen(b"esto no es una imagen", 1280)


@override_settings(IA_PROVEEDOR="ollama", OLLAMA_MODELO_VISION="qwen3-vl:2b", OLLAMA_VISION_THINK=False,
                   OLLAMA_VISION_NUM_CTX=4096, OLLAMA_VISION_NUM_PREDICT=1800, IA_VISION_MODO="directo")
def test_ollama_priorizado_esquema_estricto_y_recursos_acotados():
    cliente = MagicMock()
    cliente.__enter__.return_value = cliente
    req = httpx.Request("POST", "http://localhost:11434/api/chat")
    cliente.post.return_value = httpx.Response(200, request=req, json={"message": {"content": json.dumps(transcripcion_mano())}, "done_reason": "stop"})
    with patch("diagramador.asistente_ia.infrastructure.vision.ollama_vision.httpx.Client", return_value=cliente), \
         patch("diagramador.asistente_ia.infrastructure.vision.ollama_vision.preparar_imagen", return_value=(b"foto", "image/jpeg")), \
         patch.object(ExtractorVisionMultimodal, "_modelos_locales", return_value=["qwen3-vl:2b"]), \
         patch.object(ExtractorVisionMultimodal, "_compatible") as nube:
        resultado = ExtractorVisionMultimodal().extraer_desde_imagen(b"foto", "image/jpeg", {})
    carga = cliente.post.call_args.kwargs["json"]
    assert carga["model"] == "qwen3-vl:2b" and carga["think"] is False
    assert carga["options"]["num_ctx"] == 4096 and carga["options"]["num_predict"] == 1800
    assert carga["format"]["properties"]["clases"]["type"] == "array"
    assert carga["messages"][-1]["images"]
    assert resultado.motor == "ollama:qwen3-vl:2b"
    nube.assert_not_called()


def test_transcripcion_con_posiciones_foto_conserva_mapa_relativo():
    datos = transcripcion_mano()
    coords = {
        "Venta": (25, 25),
        "Cuota": (75, 25),
        "Cliente": (20, 55),
        "EstadoVenta": (50, 48),
        "Transaccion": (78, 48),
        "Adelanto": (78, 72),
    }
    for c in datos["clases"]:
        c["pos_x"], c["pos_y"] = coords[c["nombre"]]
    resultado = convertir_transcripcion(TranscripcionUML.model_validate(datos), "prueba", {})
    por_nombre = {a.datos["nombre"]: a.datos for a in resultado.acciones if a.tipo == "crear_clase"}
    assert por_nombre["Venta"]["origen_posicion"] == "foto"
    assert por_nombre["Venta"]["x"] < por_nombre["Cuota"]["x"]
    assert por_nombre["Venta"]["y"] < por_nombre["Cliente"]["y"]
    assert por_nombre["Transaccion"]["y"] < por_nombre["Adelanto"]["y"]
