"""Vistas delgadas para gestionar colaboradores e invitaciones."""
from __future__ import annotations

import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from diagramador.colaboracion import api as colab_api
from diagramador.colaboracion.domain.errores import (
    ColaboradorInvalido,
    EnlaceCompartidoInvalido,
    PermisoColaboracionDenegado,
)
from diagramador.colaboracion.features.compartir_enlace import services as compartir_services
from diagramador.colaboracion.features.compartir_enlace.forms import CrearEnlaceCompartidoForm
from diagramador.colaboracion.features.gestionar_colaboradores import services
from diagramador.colaboracion.features.gestionar_colaboradores.forms import (
    CambiarRolForm,
    InvitarColaboradorForm,
)


@login_required
def gestionar_colaboradores_view(request: HttpRequest, diagrama_id) -> HttpResponse:
    form = InvitarColaboradorForm(request.POST or None)
    if request.method == "POST":
        lote_raw = (request.POST.get("invitados_lote_json") or "").strip()
        if lote_raw:
            try:
                invitados = json.loads(lote_raw)
            except ValueError:
                invitados = []
            enviadas, avisos = colab_api.enviar_invitaciones_iniciales(
                request.user, diagrama_id, invitados if isinstance(invitados, list) else []
            )
            if enviadas:
                messages.success(request, f"Se enviaron {enviadas} invitación(es) correctamente.")
            for aviso in avisos:
                messages.warning(request, aviso)
            if not enviadas and not avisos:
                messages.error(request, "Agrega al menos un correo válido para invitar.")
            return redirect("colaboracion:colaboradores", diagrama_id=diagrama_id)
        if form.is_valid():
            try:
                base_url = request.build_absolute_uri("/").rstrip("/")
                inv = services.invitar_por_correo(
                    request.user,
                    diagrama_id,
                    correo=form.cleaned_data["correo"],
                    rol=form.cleaned_data["rol"],
                    mensaje=form.cleaned_data.get("mensaje", ""),
                    base_url=base_url,
                )
                if getattr(inv, "usuario_registrado", False) and getattr(inv, "correo_enviado", False):
                    messages.success(
                        request,
                        f"Invitación enviada por correo y a la campanita de {inv.nombre_destino or inv.correo_destino}.",
                    )
                elif getattr(inv, "usuario_registrado", False):
                    messages.success(
                        request,
                        f"Invitación enviada en vivo a la campanita de {inv.nombre_destino or inv.correo_destino}. "
                        "También puedes copiar el enlace directo desde «Invitaciones pendientes».",
                    )
                elif getattr(inv, "correo_enviado", False):
                    messages.success(
                        request,
                        f"Invitación enviada al correo {inv.correo_destino}. Al registrarse podrá aceptarla al instante.",
                    )
                else:
                    messages.warning(
                        request,
                        f"Invitación creada para {inv.correo_destino}, pero aún no tiene cuenta registrada y no hay SMTP configurado en .env: "
                        "copia el enlace directo de «Invitaciones pendientes» para enviárselo por WhatsApp.",
                    )
                return redirect("colaboracion:colaboradores", diagrama_id=diagrama_id)
            except (ColaboradorInvalido, PermisoColaboracionDenegado) as exc:
                messages.error(request, str(exc))
    try:
        base_url = request.build_absolute_uri("/").rstrip("/")
        panel = services.obtener_panel_colaboradores(request.user, diagrama_id, base_url=base_url)
    except (ColaboradorInvalido, PermisoColaboracionDenegado) as exc:
        messages.error(request, str(exc))
        return redirect("diagramas:lista")

    enlaces: list[dict] = []
    if panel.get("es_propietario"):
        base_url = request.build_absolute_uri("/").rstrip("/")
        try:
            enlaces = compartir_services.listar_enlaces_diagrama(
                request.user, diagrama_id, base_url=base_url
            ).get("enlaces", [])
        except (EnlaceCompartidoInvalido, PermisoColaboracionDenegado):
            enlaces = []

    tab_inicial = "qr" if request.GET.get("tab") == "qr" else "equipo"
    return render(
        request,
        "colaboracion/colaboradores.html",
        {
            **panel,
            "form": form,
            "form_enlace": CrearEnlaceCompartidoForm(),
            "enlaces": enlaces,
            "matriz_permisos": colab_api.obtener_matriz_permisos(),
            "tab_inicial": tab_inicial,
        },
    )


@login_required
@require_POST
def cambiar_rol_view(request: HttpRequest, diagrama_id, colaborador_id) -> HttpResponse:
    form = CambiarRolForm(request.POST)
    if form.is_valid():
        try:
            services.cambiar_rol_colaborador(
                request.user, diagrama_id, colaborador_id, form.cleaned_data["rol"]
            )
            messages.success(request, "Rol del colaborador actualizado.")
        except (ColaboradorInvalido, PermisoColaboracionDenegado) as exc:
            messages.error(request, str(exc))
    else:
        messages.error(request, "Selecciona un rol válido.")
    return redirect("colaboracion:colaboradores", diagrama_id=diagrama_id)


@login_required
@require_POST
def retirar_colaborador_view(request: HttpRequest, diagrama_id, colaborador_id) -> HttpResponse:
    try:
        services.retirar_colaborador(request.user, diagrama_id, colaborador_id)
        messages.success(request, "Colaborador retirado del diagrama.")
    except (ColaboradorInvalido, PermisoColaboracionDenegado) as exc:
        messages.error(request, str(exc))
    return redirect("colaboracion:colaboradores", diagrama_id=diagrama_id)


@login_required
@require_POST
def revocar_invitacion_view(request: HttpRequest, diagrama_id, invitacion_id) -> HttpResponse:
    try:
        services.revocar_invitacion(request.user, diagrama_id, invitacion_id)
        messages.info(request, "Invitación revocada.")
    except (ColaboradorInvalido, PermisoColaboracionDenegado) as exc:
        messages.error(request, str(exc))
    return redirect("colaboracion:colaboradores", diagrama_id=diagrama_id)
