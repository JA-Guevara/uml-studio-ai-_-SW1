"""RAG vectorial con espacios de modelos separados, pgvector y respaldo local."""
from __future__ import annotations

import json
import logging

from django.conf import settings
from django.db import connection, transaction
from django.db.models import Q

from diagramador.asistente_ia import contenedor
from diagramador.asistente_ia.domain.reglas import (
    BASE_CONOCIMIENTO_UML,
    buscar_conocimiento_rag,
    calcular_embedding_local,
)
from diagramador.asistente_ia.infrastructure.models import DocumentoConocimiento

logger = logging.getLogger(__name__)
MOTOR_LOCAL = "local-ngram"


def generar_embedding(texto: str) -> list[float]:
    resultado = contenedor.obtener_embeddings([texto])
    return resultado[1][0] if resultado else calcular_embedding_local(texto)


def asegurar_base_conocimiento(forzar_embeddings: bool = False) -> int:
    for item in BASE_CONOCIMIENTO_UML:
        defaults = {
            "titulo": item["titulo"],
            "contenido": item["contenido"],
            "embedding": calcular_embedding_local(f"{item['titulo']}. {item['contenido']}"),
            "embedding_motor": MOTOR_LOCAL,
        }
        if forzar_embeddings:
            DocumentoConocimiento.objects.update_or_create(clave=item["clave"], defaults=defaults)
        else:
            doc, creado = DocumentoConocimiento.objects.get_or_create(clave=item["clave"], defaults=defaults)
            if not creado and (doc.titulo != defaults["titulo"] or doc.contenido != defaults["contenido"]):
                DocumentoConocimiento.objects.filter(pk=doc.pk).update(**defaults)
    return len(BASE_CONOCIMIENTO_UML)


def indexar_resumen_diagrama(diagrama_id: str, titulo: str, modelo: dict) -> None:
    """No hace HTTP durante la transacción de guardado del lienzo."""
    clases = modelo.get("clases") or []
    resumen_clases = "; ".join(
        f"{c.get('nombre')} ({c.get('tipo_elemento')}: "
        + ", ".join(a.get("nombre", "") for a in (c.get("atributos") or [])) + ")"
        for c in clases
    )
    contenido = f"Diagrama «{titulo}» con {len(clases)} clases: {resumen_clases or 'vacío'}."
    nombre = f"Contexto del proyecto: {titulo}"
    clave = f"diagrama:{diagrama_id}"
    actual = DocumentoConocimiento.objects.filter(clave=clave).first()
    if actual and actual.titulo == nombre and actual.contenido == contenido:
        return
    DocumentoConocimiento.objects.update_or_create(
        clave=clave,
        defaults={
            "diagrama_id": diagrama_id,
            "titulo": nombre,
            "contenido": contenido,
            "embedding": calcular_embedding_local(f"{nombre}. {contenido}"),
            "embedding_motor": MOTOR_LOCAL,
        },
    )


def _serializar_doc(doc, embedding=None) -> dict:
    return {
        "clave": doc.clave,
        "titulo": doc.titulo,
        "contenido": doc.contenido,
        "embedding": doc.embedding if embedding is None else embedding,
    }


def _buscar_pgvector(docs, vector, motor, diagrama_id, top_k):
    """Persiste y compara vectores nativos en PostgreSQL; no mezcla modelos ni dimensiones."""
    if connection.vendor != "postgresql" or not getattr(settings, "PGVECTOR_ENABLED", False):
        return None
    try:
        with transaction.atomic(), connection.cursor() as cursor:
            for doc in docs:
                cursor.execute(
                    "UPDATE asistente_ia_conocimiento SET embedding_vector = %s::vector "
                    "WHERE id = %s AND embedding_motor = %s AND embedding_vector IS DISTINCT FROM %s::vector",
                    [json.dumps(doc.embedding), doc.pk, motor, json.dumps(doc.embedding)],
                )
            cursor.execute(
                "SELECT clave, titulo, contenido, 1 - (embedding_vector <=> %s::vector) AS similitud "
                "FROM asistente_ia_conocimiento WHERE embedding_motor = %s "
                "AND embedding_vector IS NOT NULL AND vector_dims(embedding_vector) = %s "
                "AND (diagrama_id IS NULL OR diagrama_id = %s::uuid) "
                "ORDER BY similitud DESC LIMIT %s",
                [json.dumps(vector), motor, len(vector), diagrama_id, top_k],
            )
            return [
                {"clave": clave, "titulo": titulo, "contenido": contenido, "similitud": round(float(score), 4)}
                for clave, titulo, contenido, score in cursor.fetchall()
                if score is not None and score > 0.05
            ]
    except Exception:
        logger.warning("pgvector no disponible; consulta RAG con respaldo JSON.")
        return None


def consultar_rag(consulta: str, diagrama_id: str | None = None, top_k: int = 3) -> list[dict]:
    asegurar_base_conocimiento()
    filtro = Q(diagrama__isnull=True)
    if diagrama_id:
        filtro |= Q(diagrama_id=diagrama_id)
    docs = list(DocumentoConocimiento.objects.filter(filtro))
    real = contenedor.obtener_embeddings([consulta])
    if real:
        proveedor, vectores = real
        consulta_vector = vectores[0]
        motor = f"{proveedor}:{len(consulta_vector)}"
        faltantes = [doc for doc in docs if doc.embedding_motor != motor or len(doc.embedding or []) != len(consulta_vector)]
        if faltantes:
            resultado = contenedor.obtener_embeddings(
                [f"{doc.titulo}. {doc.contenido}" for doc in faltantes], motor=proveedor
            )
            if resultado and resultado[0] == proveedor:
                for doc, vector in zip(faltantes, resultado[1]):
                    if len(vector) != len(consulta_vector):
                        continue
                    # No sobreescribir un resumen actualizado por otro integrante mientras se obtenía el embedding.
                    actualizado = DocumentoConocimiento.objects.filter(
                        pk=doc.pk, titulo=doc.titulo, contenido=doc.contenido
                    ).update(embedding=vector, embedding_motor=motor)
                    if actualizado:
                        doc.embedding, doc.embedding_motor = vector, motor
        compatibles = [doc for doc in docs if doc.embedding_motor == motor and len(doc.embedding or []) == len(consulta_vector)]
        if compatibles and len(compatibles) == len(docs):
            nativos = _buscar_pgvector(compatibles, consulta_vector, motor, diagrama_id, top_k)
            if nativos is not None:
                return nativos
            return buscar_conocimiento_rag(
                consulta, [_serializar_doc(d) for d in compatibles], top_k=top_k, vector_consulta=consulta_vector
            )

    # Si falla el proveedor o cambia su dimensión, comparar todos los documentos
    # en el mismo espacio local. Nunca comparar un hash con un embedding semántico.
    locales = [_serializar_doc(d, calcular_embedding_local(f"{d.titulo}. {d.contenido}")) for d in docs]
    return buscar_conocimiento_rag(consulta, locales, top_k=top_k)
