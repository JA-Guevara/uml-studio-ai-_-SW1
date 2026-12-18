"""Vistas delgadas para invitaciones recibidas y bandeja de notificaciones."""
from __future__ import annotations

import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from diagramador.colaboracion.domain.errores import InvitacionInvalida
from diagramador.colaboracion.features.responder_invitaciones import services


@login_required
def bandeja_invitaciones_view(request: HttpRequest) -> HttpResponse:
    contexto = services.listar_bandeja(request.user)
    return render(request, "colaboracion/notificaciones.html", contexto)


@login_required
@require_GET
def resumen_notificaciones_view(request: HttpRequest) -> JsonResponse:
    datos = services.listar_bandeja(request.user)
    invitaciones = [
        {
            "id": str(item["invitacion"].id),
            "diagrama_titulo": item["diagrama"]["titulo"],
            "rol": item["invitacion"].rol.title(),
            "remitente": item["remitente"]["nombre"],
            "mensaje": item["invitacion"].mensaje or "",
            "expira_en": item["invitacion"].expira_en.strftime("%d/%m %H:%M"),
            "url_aceptar": reverse(
                "colaboracion:aceptar_invitacion",
                kwargs={"invitacion_id": item["invitacion"].id},
            ),
            "url_rechazar": reverse(
                "colaboracion:rechazar_invitacion",
                kwargs={"invitacion_id": item["invitacion"].id},
            ),
        }
        for item in datos["invitaciones"][:6]
    ]
    notificaciones = [
        {
            "id": str(n.id),
            "titulo": n.titulo,
            "cuerpo": n.cuerpo,
            "leida": n.leida,
            "enlace": n.enlace or "",
            "fecha": n.fecha_creacion.strftime("%d/%m %H:%M"),
            "url_leida": reverse("colaboracion:marcar_notificacion", kwargs={"notificacion_id": n.id}),
        }
        for n in datos["notificaciones"][:8]
    ]
    return JsonResponse({
        "total": len(datos["invitaciones"]) + datos["no_leidas"],
        "total_invitaciones": len(datos["invitaciones"]),
        "no_leidas": datos["no_leidas"],
        "invitaciones": invitaciones,
        "notificaciones": notificaciones,
        "url_marcar_todas": reverse("colaboracion:marcar_todas_leidas"),
        "url_bandeja": reverse("colaboracion:mis_invitaciones"),
    })


def ver_invitacion_token_view(request: HttpRequest, token: str) -> HttpResponse:
    """Abre una invitación directa por enlace (con o sin sesión iniciada)."""
    try:
        datos = services.obtener_invitacion_por_token(token)
    except InvitacionInvalida as exc:
        messages.error(request, str(exc))
        return redirect("colaboracion:mis_invitaciones" if request.user.is_authenticated else "inicio:inicio")

    inv = datos["invitacion"]
    correo_coincide = (
        request.user.is_authenticated
        and (
            str(inv.usuario_invitado_id or "") == str(request.user.id)
            or inv.correo_destino.lower() == (getattr(request.user, "correo", "") or "").lower()
        )
    )
    return render(
        request,
        "colaboracion/invitacion_token.html",
        {
            **datos,
            "correo_coincide": correo_coincide,
            "ruta_actual": request.get_full_path(),
        },
    )


@login_required
@require_POST
def aceptar_invitacion_view(request: HttpRequest, invitacion_id) -> HttpResponse:
    try:
        diagrama = services.aceptar_invitacion(request.user, invitacion_id)
        messages.success(request, f"Te uniste a «{diagrama['titulo']}».")
        return redirect("diagramas:lienzo", slug=diagrama["slug"])
    except InvitacionInvalida as exc:
        messages.error(request, str(exc))
        return redirect("colaboracion:mis_invitaciones")


@login_required
@require_POST
def rechazar_invitacion_view(request: HttpRequest, invitacion_id) -> HttpResponse:
    try:
        services.rechazar_invitacion(request.user, invitacion_id)
        messages.info(request, "Invitación rechazada.")
    except InvitacionInvalida as exc:
        messages.error(request, str(exc))
    return redirect("colaboracion:mis_invitaciones")


@login_required
@require_POST
def marcar_leida_view(request: HttpRequest, notificacion_id) -> HttpResponse:
    services.marcar_notificacion_leida(request.user, notificacion_id)
    if "application/json" in (request.headers.get("Accept") or ""):
        return JsonResponse({"ok": True})
    return redirect("colaboracion:mis_invitaciones")


@login_required
@require_POST
def marcar_todas_leidas_view(request: HttpRequest) -> HttpResponse:
    services.marcar_todas_leidas(request.user)
    messages.info(request, "Notificaciones marcadas como leídas.")
    return redirect("colaboracion:mis_invitaciones")


@login_required
@require_POST
def suscribir_push_view(request: HttpRequest) -> JsonResponse:
    try:
        datos = json.loads(request.body.decode("utf-8"))
        endpoint = datos.get("endpoint", "")
        keys = datos.get("keys") or {}
        if not endpoint or not keys.get("p256dh") or not keys.get("auth"):
            return JsonResponse({"mensaje": "Suscripción Web Push incompleta."}, status=400)
        services.registrar_suscripcion_push(request.user, endpoint, keys["p256dh"], keys["auth"])
        return JsonResponse({"ok": True})
    except Exception:
        return JsonResponse({"mensaje": "No se pudo registrar la suscripción."}, status=400)
