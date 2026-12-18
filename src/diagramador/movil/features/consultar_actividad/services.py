"""Servicio de lectura móvil de la bitácora del diagrama."""
from __future__ import annotations

from django.utils import timezone

from diagramador.bitacora import api as bitacora_api
from diagramador.colaboracion import api as colaboracion_api
from diagramador.movil.domain.reglas import filtrar_por_desde, parsear_fecha_iso


def listar_actividad_movil(
    usuario,
    diagrama_id: str,
    *,
    desde: str | None = None,
    limite: int = 50,
) -> dict:
    corte = parsear_fecha_iso(desde)
    if not colaboracion_api.puede_ver(usuario.id, diagrama_id):
        raise PermissionError("No tienes permiso para ver la bitácora de este diagrama.")
    limite_seguro = max(1, min(int(limite), 100))
    datos = bitacora_api.actividad_reciente_diagrama(diagrama_id, limite=limite_seguro)
    eventos = [
        {
            "id": str(ev.get("id") or ""),
            "fecha": str(ev.get("fecha_iso") or ""),
            "participante": str(ev.get("autor_nombre") or "Sistema"),
            "usuario_id": str(ev.get("usuario_id") or "sistema"),
            "origen": str(ev.get("origen") or "sistema"),
            "accion": str(ev.get("accion_etiqueta") or ev.get("accion") or ""),
            "resumen": str(ev.get("resumen") or ""),
        }
        for ev in (datos.get("eventos") or [])
    ]
    filtrados = filtrar_por_desde(eventos, "fecha", corte)
    return {
        "diagrama_id": str(diagrama_id),
        "motor": str(datos.get("fuente") or "postgresql"),
        "eventos": filtrados,
        "aportes_por_usuario": list(datos.get("aportes_por_usuario") or []),
        "total": len(filtrados),
        "actualizado_en": timezone.now().isoformat(),
    }
