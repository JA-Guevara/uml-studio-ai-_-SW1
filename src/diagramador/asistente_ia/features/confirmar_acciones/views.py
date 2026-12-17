"""Vista JSON delgada para confirmar o rechazar propuestas de la IA."""
from __future__ import annotations

import json

from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, JsonResponse
from django.views.decorators.http import require_POST

from diagramador.asistente_ia.domain.errores import (
    ErrorAsistenteIA,
    PermisoIADenegado,
)
from diagramador.asistente_ia.features.confirmar_acciones import services


@login_required
@require_POST
def confirmar_acciones_view(request: HttpRequest, diagrama_id) -> JsonResponse:
    try:
        datos = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"mensaje": "JSON inválido."}, status=400)
    if not isinstance(datos, dict):
        return JsonResponse({"mensaje": "JSON inválido."}, status=400)

    try:
        res = services.resolver_solicitud(
            request.user,
            diagrama_id,
            solicitud_id=str(datos.get("solicitud_id") or ""),
            decision=str(datos.get("decision") or ""),
        )
        return JsonResponse(res)
    except PermisoIADenegado as exc:
        return JsonResponse({"mensaje": str(exc)}, status=403)
    except ErrorAsistenteIA as exc:
        return JsonResponse({"mensaje": str(exc)}, status=400)
