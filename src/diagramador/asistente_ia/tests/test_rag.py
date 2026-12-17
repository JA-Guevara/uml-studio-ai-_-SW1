"""Regresión RAG: un proveedor caído no mezcla hashes y embeddings semánticos."""
from unittest.mock import patch

import pytest

from diagramador.asistente_ia.infrastructure.models import DocumentoConocimiento
from diagramador.asistente_ia.infrastructure.rag import consultar_rag
from diagramador.asistente_ia.domain.reglas import buscar_conocimiento_rag

pytestmark = pytest.mark.django_db


def test_busqueda_no_mezcla_espacios_vectoriales():
    documentos = [{"clave": "distinto", "embedding": [1.] * 64},
                  {"clave": "compatible", "embedding": [1., 0., 0.]}]
    resultados = buscar_conocimiento_rag("consulta", documentos, vector_consulta=[1., 0., 0.])
    assert [r["clave"] for r in resultados] == ["compatible"]


def test_rag_local_sin_servicios_externos():
    with patch("diagramador.asistente_ia.contenedor.obtener_embeddings", return_value=None):
        resultados = consultar_rag("herencia UML", top_k=3)
    assert len(resultados) <= 3
    assert DocumentoConocimiento.objects.exists()
    assert not DocumentoConocimiento.objects.exclude(embedding_motor="local-ngram").exists()


def test_rag_guarda_modelo_y_dimension_del_vector():
    vector = [1.0] + [0.0] * 767

    def embeddings(textos, motor=None):
        assert motor is None or motor == "ollama:prueba"
        return "ollama:prueba", [vector for _ in textos]

    with patch("diagramador.asistente_ia.contenedor.obtener_embeddings", side_effect=embeddings):
        resultados = consultar_rag("herencia UML", top_k=3)
    assert len(resultados) == 3
    assert all(r["similitud"] == 1.0 for r in resultados)
    assert not DocumentoConocimiento.objects.exclude(embedding_motor="ollama:prueba:768").exists()


def test_embeddings_compatibles_soporta_respuesta_sin_campo_index():
    from diagramador.asistente_ia.infrastructure.proveedores.embeddings import EmbeddingsCompatibles

    vec = [1.0] + [0.0] * 63

    class RespFalsa:
        def raise_for_status(self):
            return None

        def json(self):
            return {"object": "list", "data": [{"object": "embedding", "embedding": vec}]}

    with patch("httpx.Client.post", return_value=RespFalsa()):
        res = EmbeddingsCompatibles("https://ejemplo.test/v1", "clave-demo", "gemini-embedding-001").generar(["hola"])
    assert res is not None and len(res) == 1 and len(res[0]) == 64
