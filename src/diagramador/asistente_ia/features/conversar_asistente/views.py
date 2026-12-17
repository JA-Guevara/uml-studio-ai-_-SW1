"""Vistas JSON delgadas para salud del motor y conversación colaborativa IA."""
from __future__ import annotations

import json

from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, JsonResponse
from django.views.decorators.http import require_GET

from diagramador.asistente_ia.domain.errores import ErrorAsistenteIA, PermisoIADenegado
from diagramador.asistente_ia.features.conversar_asistente import services


@login_required
@require_GET
def salud_ia_view(request: HttpRequest) -> JsonResponse:
    return JsonResponse(services.obtener_salud())


@login_required
def conversar_view(request: HttpRequest, diagrama_id) -> JsonResponse:
    if request.method == "GET":
        canal = request.GET.get("canal", "grupal")
        try:
            mensajes = services.listar_historial_chat(request.user, diagrama_id, canal=canal)
            participantes = services.listar_participantes_chat(request.user, diagrama_id)
            return JsonResponse({"mensajes": mensajes, "canal": canal, "participantes": participantes})
        except ErrorAsistenteIA as exc:
            return JsonResponse({"mensaje": str(exc)}, status=403)

    if request.method != "POST":
        return JsonResponse({"mensaje": "Método no permitido."}, status=405)

    try:
        cuerpo = json.loads(request.body.decode("utf-8"))
    except Exception:
        return JsonResponse({"mensaje": "JSON inválido."}, status=400)
    if not isinstance(cuerpo, dict) or not isinstance(cuerpo.get("mensaje"), str) or not cuerpo["mensaje"].strip():
        return JsonResponse({"mensaje": "Escribe una instrucción o pregunta para el asistente."}, status=400)

    canal = str(cuerpo.get("canal") or "grupal").strip().lower()
    if canal not in ("grupal", "privado"):
        return JsonResponse({"mensaje": "Canal de chat no válido."}, status=400)

    try:
        resultado = services.procesar_mensaje_chat(
            request.user,
            diagrama_id,
            cuerpo["mensaje"],
            tipo=cuerpo.get("tipo", "consulta"),
            canal=canal,
        )
        services.publicar_resultado_chat(diagrama_id, resultado)
        return JsonResponse(resultado)
    except PermisoIADenegado as exc:
        return JsonResponse({"mensaje": str(exc)}, status=403)
    except ErrorAsistenteIA as exc:
        return JsonResponse({"mensaje": str(exc)}, status=400)
