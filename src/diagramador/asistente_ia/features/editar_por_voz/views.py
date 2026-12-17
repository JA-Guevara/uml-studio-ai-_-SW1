"""Vista JSON delgada para dictado por voz (Whisper local o texto transcrito)."""
from __future__ import annotations

import json

from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, JsonResponse
from django.views.decorators.http import require_POST

from diagramador.asistente_ia.domain.errores import ErrorAsistenteIA, PermisoIADenegado
from diagramador.asistente_ia.features.editar_por_voz import services


@login_required
@require_POST
def editar_por_voz_view(request: HttpRequest, diagrama_id) -> JsonResponse:
    audio = request.FILES.get("audio")
    texto = request.POST.get("texto", "")
    canal = request.POST.get("canal", "grupal")
    if not audio and not texto and request.body:
        try:
            datos = json.loads(request.body.decode("utf-8"))
            texto = datos.get("texto", "")
            canal = datos.get("canal", canal)
        except Exception:
            pass
    try:
        res = services.procesar_comando_voz(
            request.user,
            diagrama_id,
            audio_bytes=audio.read() if audio else None,
            nombre_archivo=audio.name if audio else "comando.wav",
            mime=getattr(audio, "content_type", "audio/wav") if audio else "audio/wav",
            texto_transcrito=texto,
            canal=canal,
        )
        return JsonResponse(res)
    except PermisoIADenegado as exc:
        return JsonResponse({"mensaje": str(exc)}, status=403)
    except ErrorAsistenteIA as exc:
        return JsonResponse({"mensaje": str(exc)}, status=400)
