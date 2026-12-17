"""Vista delgada para consultar la bitácora auditable de un diagrama."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from diagramador.bitacora.features.consultar_bitacora import services


@login_required
def bitacora_sistema_view(request: HttpRequest) -> HttpResponse:
    filtro_diagrama = (request.GET.get("diagrama") or "").strip()
    filtro_origen = (request.GET.get("origen") or "").strip().lower()
    contexto = services.consultar_bitacora_sistema(
        request.user,
        filtro_diagrama=filtro_diagrama,
        filtro_origen=filtro_origen,
    )
    return render(request, "bitacora/sistema.html", contexto)


@login_required
def consultar_bitacora_view(request: HttpRequest, diagrama_id) -> HttpResponse:
    filtro_origen = (request.GET.get("origen") or "").strip().lower()
    filtro_usuario = (request.GET.get("usuario") or "").strip()
    try:
        contexto = services.consultar_bitacora_diagrama(
            request.user,
            diagrama_id,
            filtro_origen=filtro_origen,
            filtro_usuario=filtro_usuario,
        )
    except services.PermisoBitacoraDenegado as exc:
        messages.error(request, str(exc))
        return redirect("diagramas:lista")
    return render(request, "bitacora/consultar.html", contexto)
