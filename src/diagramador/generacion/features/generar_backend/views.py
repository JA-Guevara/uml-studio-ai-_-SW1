"""Vistas delgadas del panel de generación, previsualización y descargas Spring Boot / Full-Stack."""
from __future__ import annotations

import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render

from diagramador.generacion.domain.errores import ErrorGeneracion
from diagramador.generacion.features.generar_backend import services


@login_required
def panel_generacion_view(request: HttpRequest, diagrama_id) -> HttpResponse:
    try:
        ctx = services.obtener_contexto_panel(request.user, diagrama_id)
    except ErrorGeneracion as exc:
        messages.error(request, str(exc))
        return redirect("diagramas:lista")

    ctx["archivos_json"] = json.dumps(ctx["archivos"], ensure_ascii=False)
    ctx["tema_json"] = json.dumps(ctx["plan"].tema.model_dump(), ensure_ascii=False)
    ctx["presets_json"] = json.dumps(ctx["presets"], ensure_ascii=False)
    ctx["manifiesto_json"] = json.dumps(ctx["plan"].manifiesto_ui, ensure_ascii=False)
    return render(request, "generacion/panel.html", ctx)


@login_required
def descargar_backend_zip_view(request: HttpRequest, diagrama_id) -> HttpResponse:
    try:
        datos, nombre = services.generar_zip_backend(request.user, diagrama_id, request.GET.dict())
    except ErrorGeneracion as exc:
        messages.error(request, str(exc))
        return redirect("generacion:panel_generacion", diagrama_id=diagrama_id)
    resp = HttpResponse(datos, content_type="application/zip")
    resp["Content-Disposition"] = f'attachment; filename="{nombre}"'
    return resp


@login_required
def descargar_fullstack_zip_view(request: HttpRequest, diagrama_id) -> HttpResponse:
    try:
        datos, nombre = services.generar_zip_fullstack(request.user, diagrama_id, request.GET.dict())
    except ErrorGeneracion as exc:
        messages.error(request, str(exc))
        return redirect("generacion:panel_generacion", diagrama_id=diagrama_id)
    resp = HttpResponse(datos, content_type="application/zip")
    resp["Content-Disposition"] = f'attachment; filename="{nombre}"'
    return resp


@login_required
def descargar_ddl_sql_view(request: HttpRequest, diagrama_id) -> HttpResponse:
    try:
        datos, nombre = services.generar_archivo_ddl_sql(request.user, diagrama_id, request.GET.dict())
    except ErrorGeneracion as exc:
        messages.error(request, str(exc))
        return redirect("generacion:panel_generacion", diagrama_id=diagrama_id)
    resp = HttpResponse(datos, content_type="text/sql; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="{nombre}"'
    return resp


@login_required
def preflight_json_view(request: HttpRequest, diagrama_id) -> JsonResponse:
    try:
        _, plan = services.preparar_plan_para_usuario(request.user, diagrama_id, request.GET.dict())
    except ErrorGeneracion as exc:
        return JsonResponse({"mensaje": str(exc)}, status=403)
    return JsonResponse(
        {
            "canonical_hash": plan.canonical_hash,
            "tiene_errores": plan.tiene_errores_bloqueantes,
            "wcag": plan.wcag,
            "diagnosticos": [
                {"severidad": d.severidad, "codigo": d.codigo, "mensaje": d.mensaje}
                for d in plan.diagnosticos
            ],
            "entidades": [e.nombre for e in plan.entidades],
        }
    )
