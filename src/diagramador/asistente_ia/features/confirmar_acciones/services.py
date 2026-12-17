"""Servicio de confirmación o rechazo idempotente de acciones propuestas por la IA."""
from __future__ import annotations

from uuid import UUID

from django.db import transaction
from django.utils import timezone

from diagramador.asistente_ia.domain.contratos import AccionPlanificada
from diagramador.asistente_ia.domain.errores import (
    PermisoIADenegado,
    SolicitudAccionInvalida,
)
from diagramador.asistente_ia.infrastructure.models import MensajeAsistente, SolicitudAccionIA
from diagramador.colaboracion import api as colaboracion_api
from diagramador.diagramas import api as diagramas_api


@transaction.atomic
def resolver_solicitud(usuario, diagrama_id, solicitud_id: str, decision: str) -> dict:
    if not colaboracion_api.puede_editar(usuario.id, diagrama_id):
        raise PermisoIADenegado("Solo editores y propietarios pueden aplicar propuestas de la IA.")
    try:
        solicitud_uuid = UUID(solicitud_id)
    except (ValueError, TypeError, AttributeError) as exc:
        raise SolicitudAccionInvalida("Identificador de propuesta inválido.") from exc

    solicitud = (
        SolicitudAccionIA.objects.select_for_update()
        .select_related("mensaje")
        .filter(pk=solicitud_uuid, diagrama_id=diagrama_id)
        .first()
    )
    if not solicitud:
        raise SolicitudAccionInvalida("La propuesta de la IA no existe.")
    if (
        solicitud.mensaje
        and solicitud.mensaje.canal == MensajeAsistente.CANAL_PRIVADO
        and solicitud.mensaje.propietario_canal_id != usuario.id
    ):
        raise PermisoIADenegado("Esta propuesta pertenece al chat privado de otro integrante.")
    if solicitud.estado != SolicitudAccionIA.ESTADO_PENDIENTE:
        raise SolicitudAccionInvalida(f"Esta propuesta ya fue {solicitud.estado}.")

    decision_limpia = (decision or "").strip().lower()
    if decision_limpia not in {"confirmar", "rechazar"}:
        raise SolicitudAccionInvalida("Decisión inválida. Usa 'confirmar' o 'rechazar'.")

    solicitud.resuelta_por_id = usuario.id
    solicitud.fecha_resolucion = timezone.now()

    if decision_limpia == "rechazar":
        solicitud.estado = SolicitudAccionIA.ESTADO_RECHAZADA
        solicitud.save(update_fields=["estado", "resuelta_por_id", "fecha_resolucion"])
        return {"ok": True, "estado": solicitud.estado, "modelo": None}

    operaciones = [
        AccionPlanificada.model_validate(item).a_operacion_diagrama()
        for item in (solicitud.acciones or [])
    ]
    try:
        resultado = diagramas_api.aplicar_cambios(
            diagrama_id, operaciones, usuario_id=usuario.id, origen="ia",
        )
    except diagramas_api.ErrorDiagramas as exc:
        raise SolicitudAccionInvalida(str(exc)) from exc
    solicitud.estado = SolicitudAccionIA.ESTADO_APLICADA
    solicitud.save(update_fields=["estado", "resuelta_por_id", "fecha_resolucion"])
    return {
        "ok": True,
        "estado": solicitud.estado,
        "revision": resultado["revision"],
        "resumenes": resultado["resumenes"],
        "modelo": resultado["modelo"],
    }
