"""Vista JSON delgada para analizar imágenes de diagramas UML."""
from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, JsonResponse
from django.views.decorators.http import require_POST

from diagramador.asistente_ia.domain.errores import ErrorAsistenteIA, PermisoIADenegado
from diagramador.asistente_ia.features.imagen_a_diagrama import services
from diagramador.asistente_ia.features.imagen_a_diagrama.forms import SubirImagenUMLForm


@login_required
@require_POST
def imagen_a_diagrama_view(request: HttpRequest, diagrama_id) -> JsonResponse:
    form = SubirImagenUMLForm(request.POST, request.FILES)
    if not form.is_valid():
        return JsonResponse({"mensaje": "Sube una imagen válida (máx. 10 MB)."}, status=400)
    archivo = form.cleaned_data["imagen"]
    try:
        res = services.analizar_imagen_uml(
            request.user,
            diagrama_id,
            imagen_bytes=archivo.read(),
            nombre_archivo=archivo.name,
            mime=getattr(archivo, "content_type", "image/png"),
            canal=request.POST.get("canal", "grupal"),
        )
        return JsonResponse(res)
    except PermisoIADenegado as exc:
        return JsonResponse({"mensaje": str(exc)}, status=403)
    except ErrorAsistenteIA as exc:
        return JsonResponse({"mensaje": str(exc)}, status=400)
