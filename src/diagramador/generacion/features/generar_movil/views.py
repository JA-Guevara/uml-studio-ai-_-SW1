"""Vistas delgadas para guardar ThemeV2 y descargar el ZIP Flutter."""
from __future__ import annotations

import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect
from django.views.decorators.http import require_POST

from diagramador.generacion.domain.errores import ErrorGeneracion
from diagramador.generacion.features.generar_movil import services


@login_required
@require_POST
def guardar_tema_flutter_view(request: HttpRequest, diagrama_id) -> JsonResponse:
    try:
        datos = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"mensaje": "JSON de tema inválido."}, status=400)
    try:
        res = services.guardar_estilos_flutter(request.user, diagrama_id, datos)
        return JsonResponse(res)
    except ErrorGeneracion as exc:
        return JsonResponse({"mensaje": str(exc)}, status=403)


@login_required
def descargar_movil_zip_view(request: HttpRequest, diagrama_id) -> HttpResponse:
    try:
        datos, nombre = services.generar_zip_movil(request.user, diagrama_id, request.GET.dict())
    except ErrorGeneracion as exc:
        messages.error(request, str(exc))
        return redirect("generacion:panel_generacion", diagrama_id=diagrama_id)
    resp = HttpResponse(datos, content_type="application/zip")
    resp["Content-Disposition"] = f'attachment; filename="{nombre}"'
    return resp
