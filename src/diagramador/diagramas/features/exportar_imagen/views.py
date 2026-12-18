"""Presentación de exportar_imagen (CU17): solo llama a services.py."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.utils.decorators import method_decorator
from django.views import View

from diagramador.diagramas.domain.errores import ErrorDiagramas

from .services import ExportarImagenService


@method_decorator(login_required, name="dispatch")
class ExportarSvgView(View):
    def get(self, request, diagrama_id):
        try:
            svg, nombre = ExportarImagenService().exportar_svg(request.user, diagrama_id)
        except ErrorDiagramas as exc:
            return JsonResponse({"codigo": exc.codigo, "mensaje": exc.mensaje}, status=exc.estado_http)
        respuesta = HttpResponse(svg, content_type="image/svg+xml; charset=utf-8")
        if request.GET.get("descargar") == "1":
            respuesta["Content-Disposition"] = f'attachment; filename="{nombre}"'
        return respuesta


@method_decorator(login_required, name="dispatch")
class InformeQaView(View):
    def get(self, request, diagrama_id):
        try:
            ctx = ExportarImagenService().construir_informe_qa(request.user, diagrama_id)
        except ErrorDiagramas as exc:
            messages.error(request, exc.mensaje)
            return redirect("diagramas:lista")
        return render(request, "diagramas/informe_qa.html", ctx)
