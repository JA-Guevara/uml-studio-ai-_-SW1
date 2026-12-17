"""API pública de bitacora (PAQ-07): consulta de actividad reciente para el asistente IA."""
from __future__ import annotations

from diagramador.autenticacion import api as auth_api
from diagramador.bitacora.domain.reglas import etiqueta_accion, resumir_aportes_por_usuario
from diagramador.bitacora.infrastructure.models import EventoBitacora
from diagramador.bitacora.infrastructure.redis_streams import leer_stream_reciente


def actividad_reciente_diagrama(diagrama_id, limite: int = 40) -> dict:
    """Devuelve eventos recientes (Redis Streams si está activo o PostgreSQL) y resumen por autor."""
    eventos = leer_stream_reciente(str(diagrama_id), limite=limite)
    fuente = "redis_streams"
    if not eventos:
        fuente = "postgresql"
        qs = EventoBitacora.objects.filter(diagrama_id=diagrama_id).order_by("-fecha")[:limite]
        eventos = [
            {
                "id": str(ev.id),
                "diagrama_id": str(ev.diagrama_id),
                "usuario_id": str(ev.usuario_id) if ev.usuario_id else None,
                "origen": ev.origen,
                "accion": ev.accion,
                "accion_etiqueta": etiqueta_accion(ev.accion),
                "resumen": ev.resumen,
                "fecha_iso": ev.fecha.isoformat(),
                "metadatos": ev.metadatos or {},
                "fuente_almacen": "postgresql",
            }
            for ev in qs
        ]
    else:
        for ev in eventos:
            ev["accion_etiqueta"] = etiqueta_accion(ev.get("accion", ""))

    ids = list({ev["usuario_id"] for ev in eventos if ev.get("usuario_id")})
    mapa_usuarios = auth_api.listar_datos_publicos(ids)
    for ev in eventos:
        uid = ev.get("usuario_id")
        if uid and uid in mapa_usuarios:
            ev["autor_nombre"] = mapa_usuarios[uid]["nombre"]
        else:
            ev["autor_nombre"] = "Sistema"

    return {
        "fuente": fuente,
        "eventos": eventos,
        "aportes_por_usuario": resumir_aportes_por_usuario(eventos),
    }


def actividad_global_diagramas(
    diagramas_por_id: dict[str, dict],
    *,
    incluir_todos: bool = False,
    filtro_diagrama: str = "",
    filtro_origen: str = "",
    limite: int = 120,
) -> dict:
    """Bitácora consolidada del sistema filtrable por proyecto y origen."""
    qs = EventoBitacora.objects.all()
    if filtro_diagrama:
        qs = qs.filter(diagrama_id=filtro_diagrama)
    elif not incluir_todos:
        qs = qs.filter(diagrama_id__in=list(diagramas_por_id.keys()))
    if filtro_origen:
        qs = qs.filter(origen=filtro_origen)
    qs = qs.order_by("-fecha")[:limite]

    eventos_raw = list(qs)
    ids_usuarios = list({str(ev.usuario_id) for ev in eventos_raw if ev.usuario_id})
    mapa_usuarios = auth_api.listar_datos_publicos(ids_usuarios)

    eventos = []
    for ev in eventos_raw:
        did = str(ev.diagrama_id)
        diag = diagramas_por_id.get(did) or {}
        uid = str(ev.usuario_id) if ev.usuario_id else None
        autor = mapa_usuarios[uid]["nombre"] if uid and uid in mapa_usuarios else "Sistema"
        eventos.append({
            "id": str(ev.id),
            "diagrama_id": did,
            "diagrama_titulo": diag.get("titulo") or "Proyecto archivado",
            "diagrama_slug": diag.get("slug") or "",
            "usuario_id": uid,
            "autor_nombre": autor,
            "origen": ev.origen,
            "accion": ev.accion,
            "accion_etiqueta": etiqueta_accion(ev.accion),
            "resumen": ev.resumen,
            "fecha_iso": ev.fecha.isoformat(),
        })

    return {
        "eventos": eventos,
        "aportes_por_usuario": resumir_aportes_por_usuario(eventos),
    }
