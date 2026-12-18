"""Vistas delgadas para descargar o previsualizar XMI 1.1 y XMI 2.1 (Enterprise Architect)."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect

from diagramador.intercambio_xmi.domain.errores import PermisoXMIDenegado, XMIMalFormado
from diagramador.intercambio_xmi.features.exportar_xmi import services


@login_required
def exportar_xmi_view(request: HttpRequest, diagrama_id) -> HttpResponse:
    formato = services.normalizar_formato_xmi(request.GET.get("formato"))
    try:
        xml, nombre = services.exportar_diagrama_xmi(request.user, diagrama_id, formato=formato)
    except PermisoXMIDenegado as exc:
        messages.error(request, str(exc))
        return redirect("diagramas:lista")
    except XMIMalFormado as exc:
        return HttpResponse(str(exc), status=422, content_type="text/plain; charset=utf-8")
    # UTF-8 con BOM para que Enterprise Architect (MSXML en Windows) conserve ñ y tildes sin corromperlos.
    contenido = b"\xef\xbb\xbf" + xml.encode("utf-8")
    respuesta = HttpResponse(contenido, content_type="application/xml; charset=utf-8")
    respuesta["Content-Disposition"] = f'attachment; filename="{nombre}"'
    return respuesta


@login_required
def preview_xmi_view(request: HttpRequest, diagrama_id) -> JsonResponse:
    formato = services.normalizar_formato_xmi(request.GET.get("formato"))
    try:
        xml, nombre = services.exportar_diagrama_xmi(request.user, diagrama_id, formato=formato)
    except PermisoXMIDenegado as exc:
        return JsonResponse({"mensaje": str(exc)}, status=403)
    except XMIMalFormado as exc:
        return JsonResponse({"mensaje": str(exc)}, status=422)
    return JsonResponse({"archivo": nombre, "formato": formato, "xmi": xml})
