"""RAG vectorial con espacios de modelos separados, pgvector y respaldo local."""
from __future__ import annotations

import json
import logging

from django.conf import settings
from django.core.cache import cache
from django.db import connection, transaction
from django.db.models import Q

from diagramador.asistente_ia import contenedor
from diagramador.asistente_ia.domain.reglas import (
    BASE_CONOCIMIENTO_UML,
    buscar_conocimiento_rag,
    calcular_embedding_local,
)
from diagramador.asistente_ia.infrastructure.models import (
    DocumentoConocimiento,
    MensajeAsistente,
    SolicitudAccionIA,
)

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


def construir_resumen_compacto_diagrama(
    titulo: str,
    modelo: dict,
    validacion: dict | None = None,
) -> str:
    """Resumen UML 2.5 compacto (~70 % menos tokens que JSON) pensado para caché persistente y Ollama 4 GB."""
    clases = modelo.get("clases") or []
    relaciones = modelo.get("relaciones") or []
    notas = modelo.get("notas") or []
    nombres = {c.get("id"): c.get("nombre") for c in clases}

    lineas = [f"DIAGRAMA «{titulo}» (clases: {len(clases)}, relaciones: {len(relaciones)}, notas: {len(notas)})"]
    if clases:
        lineas.append("CLASES:")
        for c in clases[:30]:
            tipo = c.get("tipo_elemento") or "clase"
            est = f" «{c.get('estereotipo')}»" if c.get("estereotipo") else ""
            if tipo == "enumeracion":
                vals = ", ".join(c.get("valores_enum") or [])
                lineas.append(f"- {c.get('nombre')} [enum{est}]: {vals or '(sin valores)'}")
                continue
            atrs = ", ".join(
                f"{a.get('visibilidad', '-')}{a.get('nombre')}:{a.get('tipo', 'String')}"
                + (" PK" if a.get("es_clave_primaria") else "")
                + ("*" if a.get("requerido") else "")
                for a in (c.get("atributos") or [])
            )
            mets = ", ".join(
                f"{m.get('visibilidad', '+')}{m.get('nombre')}("
                + ",".join(f"{p.get('nombre')}:{p.get('tipo', 'String')}" for p in (m.get("parametros") or []))
                + f"):{m.get('tipo_retorno', 'void')}"
                for m in (c.get("metodos") or [])
            )
            bloque = f"- {c.get('nombre')} [{tipo}{est}]"
            if atrs:
                bloque += f" | attrs: {atrs}"
            elif tipo in {"clase", "abstracta"}:
                bloque += " | attrs: (NINGUNO - clase vacía)"
            if mets:
                bloque += f" | mets: {mets}"
            lineas.append(bloque)
    if relaciones:
        lineas.append("RELACIONES EXISTENTES (no duplicar):")
        for r in relaciones[:40]:
            rid = f"[{r.get('id')}] " if r.get("id") else ""
            mo = f" [{r.get('multiplicidad_origen')}]" if r.get("multiplicidad_origen") else ""
            md = f" [{r.get('multiplicidad_destino')}]" if r.get("multiplicidad_destino") else ""
            et = f" ({r.get('etiqueta')})" if r.get("etiqueta") else ""
            roles = []
            if r.get("rol_origen"):
                roles.append(f"rol_origen={r.get('rol_origen')}")
            if r.get("rol_destino"):
                roles.append(f"rol_destino={r.get('rol_destino')}")
            if r.get("clase_asociativa_id"):
                asoc = nombres.get(r.get("clase_asociativa_id"), r.get("clase_asociativa_id"))
                roles.append(f"clase_asociativa={asoc}")
            extra_rel = f" {{{', '.join(roles)}}}" if roles else ""
            lineas.append(
                f"- {rid}{nombres.get(r.get('origen_id'), '?')}{mo} --{r.get('tipo', 'asociacion')}{et}-->{md} {nombres.get(r.get('destino_id'), '?')}{extra_rel}"
            )
    conectadas = {
        cid
        for r in relaciones
        for cid in (r.get("origen_id"), r.get("destino_id"), r.get("clase_asociativa_id"))
        if cid
    }
    aisladas = [c.get("nombre") for c in clases if c.get("nombre") and c.get("id") not in conectadas]
    if aisladas and len(clases) >= 2:
        lineas.append(f"CLASES SIN RELACIONES (aisladas): {', '.join(aisladas[:20])}")
    vacias = [
        c.get("nombre")
        for c in clases
        if c.get("nombre")
        and (c.get("tipo_elemento") or "clase") in {"clase", "abstracta"}
        and not (c.get("atributos") or [])
    ]
    if vacias:
        lineas.append(f"CLASES SIN ATRIBUTOS (en blanco): {', '.join(vacias[:20])}")
    heredan = {r.get("origen_id") for r in relaciones if r.get("tipo") == "herencia"}
    sin_pk = [
        c.get("nombre")
        for c in clases
        if c.get("nombre")
        and (c.get("tipo_elemento") or "clase") == "clase"
        and (c.get("atributos") or [])
        and c.get("id") not in heredan
        and not any(
            a.get("es_clave_primaria") or str(a.get("nombre") or "").strip().lower() == "id"
            for a in (c.get("atributos") or [])
        )
    ]
    if sin_pk:
        lineas.append(f"CLASES SIN CLAVE PRIMARIA (sin id PK): {', '.join(sin_pk[:20])}")
    if len(clases) > 30 or len(relaciones) > 40:
        lineas.append(
            f"NOTA DE TRUNCAMIENTO: incluidas {min(len(clases), 30)}/{len(clases)} clases "
            f"y {min(len(relaciones), 40)}/{len(relaciones)} relaciones."
        )
    if notas:
        notas_txt = []
        for n in notas[:10]:
            txt = str(n.get("texto", ""))[:120]
            ref = nombres.get(n.get("conectada_a_id"))
            notas_txt.append(f"{txt} (en {ref})" if ref else txt)
        lineas.append("NOTAS: " + " | ".join(notas_txt))
    if validacion:
        puntaje = validacion.get("puntaje", 100)
        avisos = [h.get("mensaje", "") for h in (validacion.get("hallazgos") or [])[:6]]
        lineas.append(f"QA: {puntaje}/100" + (f" | Avisos: {'; '.join(avisos)}" if avisos else " (sin avisos)"))
    return "\n".join(lineas)


def indexar_resumen_diagrama(
    diagrama_id: str,
    titulo: str,
    modelo: dict,
    *,
    validacion: dict | None = None,
    revision: int | None = None,
) -> str:
    """Persiste el contexto compacto por diagrama en DocumentoConocimiento (y caché por revisión)."""
    contenido = construir_resumen_compacto_diagrama(titulo, modelo, validacion=validacion)
    nombre = f"Contexto del proyecto: {titulo}"
    clave = f"diagrama:{diagrama_id}"
    actual = DocumentoConocimiento.objects.filter(clave=clave).first()
    if not actual or actual.titulo != nombre or actual.contenido != contenido:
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
    if revision is not None:
        try:
            cache.set(f"diagramador:ia:ctx:v3:{diagrama_id}:{revision}", contenido, timeout=1800)
        except Exception:
            pass
    return contenido


def obtener_o_actualizar_contexto_diagrama(
    diagrama_id: str,
    titulo: str,
    revision: int,
    modelo: dict,
    validacion: dict | None = None,
) -> str:
    """Lee el contexto guardado para (diagrama, revisión) sin recalcularlo en cada mensaje del chat."""
    clave_cache = f"diagramador:ia:ctx:v3:{diagrama_id}:{revision}"
    try:
        en_cache = cache.get(clave_cache)
        if isinstance(en_cache, str) and en_cache:
            return en_cache
    except Exception:
        pass
    return indexar_resumen_diagrama(diagrama_id, titulo, modelo, validacion=validacion, revision=revision)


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
    qs = DocumentoConocimiento.objects.filter(filtro)
    if diagrama_id:
        # El contexto vivo del propio diagrama ya se inyecta directamente en cada turno;
        # excluirlo evita duplicar tokens y desplazar conocimiento UML/guía útil.
        qs = qs.exclude(clave=f"diagrama:{diagrama_id}")
    docs = list(qs)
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


def _contar_vectores_nativos_pgvector() -> int:
    if connection.vendor != "postgresql" or not getattr(settings, "PGVECTOR_ENABLED", False):
        return 0
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM asistente_ia_conocimiento WHERE embedding_vector IS NOT NULL")
            fila = cursor.fetchone()
            return int(fila[0]) if fila else 0
    except Exception:
        return 0


def resumen_telemetria_ia() -> dict:
    """Agrega métricas de uso de IA híbrida (local vs nube) y cobertura vectorial pgvector."""
    asegurar_base_conocimiento()
    motores_resp = list(
        MensajeAsistente.objects.filter(rol=MensajeAsistente.ROL_ASISTENTE).values_list("motor", flat=True)
    )
    local_ollama = 0
    nube_gemini = 0
    reglas = 0
    for m in motores_resp:
        low = (m or "").lower()
        if low.startswith(("ollama", "lmstudio", "local:")):
            local_ollama += 1
        elif low.startswith(("gemini", "openai")):
            nube_gemini += 1
        else:
            reglas += 1

    total_resp = len(motores_resp)
    pct_local = round(local_ollama * 100 / total_resp) if total_resp else 0
    pct_nube = round(nube_gemini * 100 / total_resp) if total_resp else 0
    pct_reglas = max(0, 100 - pct_local - pct_nube) if total_resp else 0

    solicitudes_total = SolicitudAccionIA.objects.count()
    solicitudes_aplicadas = SolicitudAccionIA.objects.filter(estado=SolicitudAccionIA.ESTADO_APLICADA).count()
    solicitudes_rechazadas = SolicitudAccionIA.objects.filter(estado=SolicitudAccionIA.ESTADO_RECHAZADA).count()

    docs = list(DocumentoConocimiento.objects.values_list("embedding_motor", flat=True))
    total_docs = len(docs)
    motores_emb: dict[str, int] = {}
    for em in docs:
        clave = em or MOTOR_LOCAL
        motores_emb[clave] = motores_emb.get(clave, 0) + 1

    pgvector_activo = bool(connection.vendor == "postgresql" and getattr(settings, "PGVECTOR_ENABLED", False))
    con_vector_nativo = _contar_vectores_nativos_pgvector() if pgvector_activo else 0
    pct_vector = round(con_vector_nativo * 100 / total_docs) if total_docs else 0

    return {
        "total_respuestas": total_resp,
        "local_ollama": local_ollama,
        "nube_gemini": nube_gemini,
        "reglas": reglas,
        "pct_local": pct_local,
        "pct_nube": pct_nube,
        "pct_reglas": pct_reglas,
        "solicitudes_total": solicitudes_total,
        "solicitudes_aplicadas": solicitudes_aplicadas,
        "solicitudes_rechazadas": solicitudes_rechazadas,
        "pgvector_activo": pgvector_activo,
        "total_docs": total_docs,
        "con_vector_nativo": con_vector_nativo,
        "pct_vector": pct_vector,
        "motores_embedding": [{"motor": k, "cantidad": v} for k, v in sorted(motores_emb.items())],
    }


def reindexar_base_pgvector() -> dict:
    """Recalcula embeddings semánticos (Ollama/nube) y puebla embedding_vector en PostgreSQL."""
    asegurar_base_conocimiento()
    docs = list(DocumentoConocimiento.objects.all())
    total = len(docs)
    if not total:
        return {"ok": True, "total": 0, "actualizados": 0, "motor": MOTOR_LOCAL, "mensaje": "No hay documentos RAG."}

    textos = [f"{d.titulo}. {d.contenido}" for d in docs]
    real = contenedor.obtener_embeddings(textos)
    if not real:
        # Sincronizar al menos la columna pgvector para los documentos cuyo motor ya sea homogéneo
        pgvector_activo = bool(connection.vendor == "postgresql" and getattr(settings, "PGVECTOR_ENABLED", False))
        sincronizados = 0
        if pgvector_activo:
            try:
                with transaction.atomic(), connection.cursor() as cursor:
                    for doc in docs:
                        if isinstance(doc.embedding, list) and doc.embedding:
                            cursor.execute(
                                "UPDATE asistente_ia_conocimiento SET embedding_vector = %s::vector "
                                "WHERE id = %s AND embedding_vector IS NULL",
                                [json.dumps(doc.embedding), doc.pk],
                            )
                            sincronizados += cursor.rowcount
            except Exception:
                logger.warning("No se pudo sincronizar embedding_vector en modo respaldo.")
        return {
            "ok": False,
            "total": total,
            "actualizados": sincronizados,
            "motor": MOTOR_LOCAL,
            "mensaje": (
                f"Ollama/proveedor de embeddings no respondió ahora; se sincronizaron {sincronizados} "
                "vectores pendientes con el índice actual. Enciende ia-conectar-vm.ps1 para usar nomic-embed-text."
            ),
        }

    proveedor, vectores = real
    dim = len(vectores[0]) if vectores else 0
    motor = f"{proveedor}:{dim}"
    actualizados = 0
    pgvector_activo = bool(connection.vendor == "postgresql" and getattr(settings, "PGVECTOR_ENABLED", False))

    with transaction.atomic():
        for doc, vector in zip(docs, vectores):
            if not vector or len(vector) != dim:
                continue
            DocumentoConocimiento.objects.filter(pk=doc.pk).update(embedding=vector, embedding_motor=motor)
            if pgvector_activo:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "UPDATE asistente_ia_conocimiento SET embedding_vector = %s::vector WHERE id = %s",
                        [json.dumps(vector), doc.pk],
                    )
            actualizados += 1

    return {
        "ok": True,
        "total": total,
        "actualizados": actualizados,
        "motor": motor,
        "mensaje": f"Reindexado completo: {actualizados}/{total} documentos con vectores nativos ({motor}).",
    }
