"""Vistas delgadas para gestionar y consumir enlaces compartidos con QR."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from diagramador.colaboracion.domain.errores import (
    EnlaceCompartidoInvalido,
    PermisoColaboracionDenegado,
)
from diagramador.colaboracion.features.compartir_enlace import services
from diagramador.colaboracion.features.compartir_enlace.forms import (
    CrearEnlaceCompartidoForm,
)


@login_required
def compartir_diagrama_view(request: HttpRequest, diagrama_id) -> HttpResponse:
    form = CrearEnlaceCompartidoForm(request.POST or None)
    if request.method == "POST":
        if form.is_valid():
            try:
                services.crear_enlace(
                    request.user,
                    diagrama_id,
                    etiqueta=form.cleaned_data.get("etiqueta", ""),
                    tipo=form.cleaned_data["tipo"],
                    rol_otorgado=form.cleaned_data["rol_otorgado"],
                    dias_vigencia=form.cleaned_data["dias_vigencia"],
                    max_usos=form.cleaned_data.get("max_usos"),
                )
                messages.success(request, "Enlace compartido y código QR generados.")
                if request.POST.get("volver_a") == "equipo":
                    return redirect(f"/colaboracion/diagramas/{diagrama_id}/equipo/?tab=qr")
                return redirect("colaboracion:compartir", diagrama_id=diagrama_id)
            except (EnlaceCompartidoInvalido, PermisoColaboracionDenegado) as exc:
                messages.error(request, str(exc))

    base_url = request.build_absolute_uri("/").rstrip("/")
    try:
        contexto = services.listar_enlaces_diagrama(request.user, diagrama_id, base_url=base_url)
    except (EnlaceCompartidoInvalido, PermisoColaboracionDenegado) as exc:
        messages.error(request, str(exc))
        return redirect("diagramas:lista")

    return render(request, "colaboracion/compartir.html", {**contexto, "form": form})


@login_required
@require_POST
def revocar_enlace_view(request: HttpRequest, diagrama_id, enlace_id) -> HttpResponse:
    try:
        services.revocar_enlace(request.user, diagrama_id, enlace_id)
        messages.info(request, "Enlace compartido revocado.")
    except (EnlaceCompartidoInvalido, PermisoColaboracionDenegado) as exc:
        messages.error(request, str(exc))
    if request.POST.get("volver_a") == "equipo":
        return redirect(f"/colaboracion/diagramas/{diagrama_id}/equipo/?tab=qr")
    return redirect("colaboracion:compartir", diagrama_id=diagrama_id)


def vista_publica_view(request: HttpRequest, token: str) -> HttpResponse:
    try:
        contexto = services.obtener_vista_publica(token)
    except EnlaceCompartidoInvalido as exc:
        return render(
            request,
            "colaboracion/vista_publica.html",
            {"error": str(exc)},
            status=404,
        )
    return render(request, "colaboracion/vista_publica.html", contexto)


@login_required
def unirse_por_enlace_view(request: HttpRequest, token: str) -> HttpResponse:
    if request.method == "POST":
        try:
            diagrama = services.consumir_enlace_union(request.user, token)
            messages.success(request, f"Ahora colaboras en «{diagrama['titulo']}».")
            return redirect("diagramas:lienzo", slug=diagrama["slug"])
        except EnlaceCompartidoInvalido as exc:
            messages.error(request, str(exc))
            return redirect("diagramas:lista")

    try:
        contexto = services.inspeccionar_enlace_union(token)
    except EnlaceCompartidoInvalido as exc:
        return render(request, "colaboracion/unirse.html", {"error": str(exc)}, status=404)
    return render(request, "colaboracion/unirse.html", contexto)
