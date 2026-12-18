"""Vistas delgadas del panel de administración global de la plataforma."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse, HttpResponseForbidden
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from diagramador.autenticacion import api as autenticacion_api

from . import services


def _es_admin(usuario) -> bool:
    return bool(usuario and usuario.is_authenticated and (usuario.is_staff or usuario.is_superuser))


@login_required
def panel_administracion_view(request: HttpRequest) -> HttpResponse:
    if not _es_admin(request.user):
        return HttpResponseForbidden("Solo los administradores de la plataforma pueden acceder a este panel.")
    busqueda = (request.GET.get("q") or "").strip()
    tab = "config" if request.GET.get("tab") == "config" else "usuarios"
    contexto = services.obtener_contexto_administracion(busqueda=busqueda)
    contexto["tab_inicial"] = tab
    return render(request, "inicio/administracion.html", contexto)


@login_required
@require_POST
def crear_usuario_admin_view(request: HttpRequest) -> HttpResponse:
    if not _es_admin(request.user):
        return HttpResponseForbidden("Permiso denegado.")
    try:
        creado = services.crear_usuario_admin(
            nombre=request.POST.get("nombre", ""),
            correo=request.POST.get("correo", ""),
            password=request.POST.get("password", ""),
            es_admin=request.POST.get("rol_global") == "admin",
        )
        messages.success(
            request,
            f"Usuario «{creado['nombre']}» ({creado['correo']}) creado correctamente. Ya puedes invitarlo a cualquier proyecto.",
        )
    except autenticacion_api.ErrorAutenticacion as exc:
        messages.error(request, str(exc))
    return redirect("inicio:administracion")


@login_required
@require_POST
def actualizar_usuario_admin_view(request: HttpRequest, usuario_id) -> HttpResponse:
    if not _es_admin(request.user):
        return HttpResponseForbidden("Permiso denegado.")
    accion = (request.POST.get("accion") or "").strip()
    try:
        actualizado = services.actualizar_usuario_admin(request.user, usuario_id, accion=accion)
        estado = "Administrador" if actualizado["es_admin"] else "Usuario estándar"
        activo = "activo" if actualizado["activo"] else "desactivado"
        messages.success(request, f"Cuenta «{actualizado['nombre']}» actualizada ({estado}, {activo}).")
    except autenticacion_api.ErrorAutenticacion as exc:
        messages.error(request, str(exc))
    return redirect("inicio:administracion")


@login_required
@require_POST
def reindexar_pgvector_admin_view(request: HttpRequest) -> HttpResponse:
    if not _es_admin(request.user):
        return HttpResponseForbidden("Permiso denegado.")
    resultado = services.reindexar_base_vectorial()
    if resultado.get("ok"):
        messages.success(request, resultado.get("mensaje", "Base vectorial reindexada."))
    else:
        messages.warning(request, resultado.get("mensaje", "Reindexado parcial con respaldo local."))
    return redirect("/administracion/?tab=config")
