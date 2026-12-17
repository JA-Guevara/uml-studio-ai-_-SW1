"""Presentación de versionar_diagrama (CU06): solo llama a services.py."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils.decorators import method_decorator
from django.views import View

from diagramador.diagramas.domain.errores import ErrorDiagramas

from .forms import CrearVersionForm
from .services import VersionarDiagramaService


@method_decorator(login_required, name="dispatch")
class HistorialVersionesView(View):
    def get(self, request, diagrama_id):
        servicio = VersionarDiagramaService()
        try:
            datos = servicio.listar(request.user, diagrama_id)
        except ErrorDiagramas as exc:
            messages.error(request, exc.mensaje)
            return redirect("diagramas:lista")

        comparacion = None
        desde = request.GET.get("desde")
        hasta = request.GET.get("hasta", "actual")
        if desde:
            try:
                comparacion = servicio.comparar(
                    request.user, diagrama_id, desde_version_id=desde, hasta_version_id=hasta
                )
            except ErrorDiagramas as exc:
                messages.warning(request, exc.mensaje)

        return render(
            request,
            "diagramas/versiones.html",
            {
                **datos,
                "form_version": CrearVersionForm(),
                "comparacion": comparacion,
                "desde_sel": desde or "",
                "hasta_sel": hasta,
            },
        )


@method_decorator(login_required, name="dispatch")
class GuardarVersionView(View):
    def post(self, request, diagrama_id):
        form = CrearVersionForm(request.POST)
        if not form.is_valid():
            messages.error(request, "Escribe un nombre válido para la versión.")
            return redirect("diagramas:versiones", diagrama_id=diagrama_id)
        try:
            version = VersionarDiagramaService().guardar_version(
                request.user,
                diagrama_id,
                nombre=form.cleaned_data["nombre"],
                descripcion=form.cleaned_data.get("descripcion", ""),
            )
            messages.success(request, f"Versión v{version.numero} «{version.nombre}» guardada.")
        except ErrorDiagramas as exc:
            messages.warning(request, exc.mensaje)
        return redirect("diagramas:versiones", diagrama_id=diagrama_id)


@method_decorator(login_required, name="dispatch")
class RestaurarVersionView(View):
    def post(self, request, diagrama_id, version_id):
        try:
            version = VersionarDiagramaService().restaurar(request.user, diagrama_id, version_id)
            messages.success(
                request,
                f"Se restauró la versión v{version.numero} y se guardó un respaldo automático previo.",
            )
        except ErrorDiagramas as exc:
            messages.error(request, exc.mensaje)
        return redirect("diagramas:versiones", diagrama_id=diagrama_id)


@method_decorator(login_required, name="dispatch")
class CompararVersionesApiView(View):
    def get(self, request, diagrama_id):
        desde = request.GET.get("desde", "")
        hasta = request.GET.get("hasta", "actual")
        try:
            datos = VersionarDiagramaService().comparar(
                request.user, diagrama_id, desde_version_id=desde, hasta_version_id=hasta
            )
            return JsonResponse(datos)
        except ErrorDiagramas as exc:
            return JsonResponse({"codigo": exc.codigo, "mensaje": exc.mensaje}, status=exc.estado_http)
