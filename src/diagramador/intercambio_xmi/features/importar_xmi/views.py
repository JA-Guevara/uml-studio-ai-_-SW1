"""Vista delgada para importar archivos XMI de Enterprise Architect."""
from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render

from diagramador.intercambio_xmi.domain.errores import ErrorXMI
from diagramador.intercambio_xmi.features.importar_xmi import services
from diagramador.intercambio_xmi.features.importar_xmi.forms import ImportarXMIForm


@login_required
def importar_xmi_view(request: HttpRequest) -> HttpResponse:
    form = ImportarXMIForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        archivo = form.cleaned_data["archivo"]
        try:
            res = services.importar_archivo_xmi(
                request.user,
                contenido_bytes=archivo.read(),
                nombre_archivo=archivo.name,
                titulo_override=form.cleaned_data.get("titulo", ""),
                diagrama_destino_id=form.cleaned_data.get("diagrama_destino", ""),
                modo_destino=form.cleaned_data.get("modo_destino", "fusionar"),
            )
            if res.get("modo") == "fusionar" and res.get("fusion"):
                f = res["fusion"]
                messages.success(
                    request,
                    f"XMI fusionado: +{f['clases_nuevas']} clases nuevas, "
                    f"{f['clases_actualizadas']} actualizadas y +{f['relaciones_nuevas']} relaciones.",
                )
            else:
                messages.success(
                    request,
                    f"XMI importado: {res['total_clases']} clases y {res['total_relaciones']} relaciones.",
                )
            return redirect("diagramas:lienzo", slug=res["diagrama"]["slug"])
        except ErrorXMI as exc:
            messages.error(request, str(exc))

    diagramas_editables = services.listar_diagramas_editables(request.user)
    destino_preseleccionado = (request.POST.get("diagrama_destino") or request.GET.get("destino") or "").strip()
    return render(
        request,
        "intercambio_xmi/importar.html",
        {
            "form": form,
            "diagramas_editables": diagramas_editables,
            "destino_preseleccionado": destino_preseleccionado,
        },
    )
