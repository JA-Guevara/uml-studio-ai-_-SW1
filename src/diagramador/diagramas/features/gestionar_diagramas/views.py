"""Presentación de gestionar_diagramas (CU04): solo llama a services.py."""
from __future__ import annotations

import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views import View

from diagramador.diagramas.domain.errores import ErrorDiagramas

from .forms import CrearDiagramaForm, RenombrarDiagramaForm
from .services import GestionarDiagramasService


def _parsear_invitados_post(request) -> list[dict]:
    crudo = (request.POST.get("invitados_json") or "").strip()
    if crudo:
        try:
            datos = json.loads(crudo)
            if isinstance(datos, list):
                return [x for x in datos if isinstance(x, dict)]
        except ValueError:
            pass
    correos = request.POST.getlist("invitado_correo")
    roles = request.POST.getlist("invitado_rol")
    return [
        {"correo": c, "rol": roles[idx] if idx < len(roles) else "editor"}
        for idx, c in enumerate(correos)
        if c.strip()
    ]


@method_decorator(login_required, name="dispatch")
class ListaDiagramasView(View):
    def get(self, request):
        servicio = GestionarDiagramasService()
        busqueda = request.GET.get("q", "")
        filtro = request.GET.get("filtro", "todos")
        diagramas = servicio.listar(request.user, busqueda=busqueda, filtro=filtro)
        contexto = {
            "diagramas": diagramas,
            "busqueda": busqueda,
            "filtro": filtro,
            "plantillas": servicio.catalogo_plantillas(),
            "matriz_permisos": servicio.matriz_permisos(),
            "form_crear": CrearDiagramaForm(),
            "abrir_nuevo": request.GET.get("nuevo") == "1",
            "modo_nuevo": request.GET.get("modo", "plantilla"),
        }
        if request.headers.get("HX-Request"):
            return render(request, "diagramas/parciales/rejilla_diagramas.html", contexto)
        return render(request, "diagramas/lista.html", contexto)


@method_decorator(login_required, name="dispatch")
class CrearDiagramaView(View):
    def _aplicar_acceso_y_redirigir(self, request, servicio, diagrama, mensaje_base: str):
        invitados = _parsear_invitados_post(request)
        crear_qr = request.POST.get("generar_qr_inicial") == "1"
        try:
            dias_enlace = int(request.POST.get("dias_enlace_inicial") or 14)
        except ValueError:
            dias_enlace = 14
        acceso = servicio.configurar_acceso_inicial(
            request.user,
            diagrama.id,
            invitados=invitados,
            crear_qr=crear_qr,
            tipo_enlace=request.POST.get("tipo_enlace_inicial") or "solo_lectura",
            rol_enlace=request.POST.get("rol_enlace_inicial") or "editor",
            dias_enlace=max(1, min(365, dias_enlace)),
        )
        partes = [mensaje_base]
        if acceso["invitaciones_enviadas"]:
            partes.append(f"{acceso['invitaciones_enviadas']} invitación(es) enviada(s).")
        if acceso["qr_creado"]:
            partes.append("Enlace y código QR generados.")
        if "modo respaldo" in mensaje_base.lower():
            messages.warning(request, " ".join(partes))
        else:
            messages.success(request, " ".join(partes))
        for aviso in acceso["avisos"]:
            messages.warning(request, f"Invitación omitida · {aviso}")
        if request.POST.get("ir_a_acceso") == "1":
            return redirect(f"/colaboracion/diagramas/{diagrama.id}/equipo/?tab=qr")
        if request.POST.get("origen") == "imagen":
            return redirect(reverse("diagramas:lienzo", kwargs={"slug": diagrama.slug}) + "?foto=1")
        return redirect("diagramas:lienzo", slug=diagrama.slug)

    def post(self, request):
        origen = (request.POST.get("origen") or "plantilla").strip().lower()
        titulo = (request.POST.get("titulo") or "").strip()
        descripcion = (request.POST.get("descripcion") or "").strip()
        servicio = GestionarDiagramasService()

        try:
            if origen == "imagen":
                archivo = request.FILES.get("imagen")
                if not archivo:
                    messages.error(request, "Selecciona una imagen o captura una foto con la cámara.")
                    return redirect("/diagramas/?nuevo=1&modo=imagen")
                diagrama, aviso = servicio.crear_desde_imagen(
                    request.user,
                    titulo=titulo,
                    descripcion=descripcion,
                    imagen_bytes=archivo.read(),
                    mime=archivo.content_type or "image/png",
                    nombre_archivo=archivo.name,
                )
                return self._aplicar_acceso_y_redirigir(request, servicio, diagrama, aviso)

            if origen == "xmi":
                archivo = request.FILES.get("archivo_xmi")
                if not archivo:
                    messages.error(request, "Selecciona un archivo .xmi o .xml para importar.")
                    return redirect("/diagramas/?nuevo=1&modo=xmi")
                diagrama, aviso = servicio.crear_desde_xmi(
                    request.user,
                    titulo=titulo,
                    descripcion=descripcion,
                    contenido_bytes=archivo.read(),
                    nombre_archivo=archivo.name,
                )
                return self._aplicar_acceso_y_redirigir(request, servicio, diagrama, aviso)

            if origen == "ia":
                prompt_ia = request.POST.get("prompt_ia", "")
                diagrama, aviso = servicio.crear_desde_ia(
                    request.user,
                    titulo=titulo,
                    descripcion=descripcion,
                    prompt_ia=prompt_ia,
                )
                return self._aplicar_acceso_y_redirigir(request, servicio, diagrama, aviso)

            form = CrearDiagramaForm(request.POST)
            if not form.is_valid():
                messages.error(request, "Revisa los datos del diagrama antes de continuar.")
                return redirect("diagramas:lista")
            diagrama = servicio.crear(request.user, form.a_datos())
        except ErrorDiagramas as exc:
            messages.error(request, exc.mensaje)
            return redirect(f"/diagramas/?nuevo=1&modo={origen}")
        return self._aplicar_acceso_y_redirigir(
            request, servicio, diagrama, f"Proyecto «{diagrama.titulo}» creado."
        )


@method_decorator(login_required, name="dispatch")
class RenombrarDiagramaView(View):
    def post(self, request, diagrama_id):
        form = RenombrarDiagramaForm(request.POST)
        if not form.is_valid():
            messages.error(request, "El título debe tener entre 2 y 150 caracteres.")
            return redirect("diagramas:lista")
        try:
            diagrama = GestionarDiagramasService().renombrar(
                request.user,
                diagrama_id,
                form.cleaned_data["titulo"],
                form.cleaned_data.get("descripcion", ""),
            )
            messages.success(request, f"Diagrama actualizado a «{diagrama.titulo}».")
        except ErrorDiagramas as exc:
            messages.error(request, exc.mensaje)
        return redirect(request.POST.get("next") or "diagramas:lista")


@method_decorator(login_required, name="dispatch")
class DuplicarDiagramaView(View):
    def post(self, request, diagrama_id):
        try:
            copia = GestionarDiagramasService().duplicar(request.user, diagrama_id)
            messages.success(request, f"Se creó la copia «{copia.titulo}».")
            return redirect("diagramas:lienzo", slug=copia.slug)
        except ErrorDiagramas as exc:
            messages.error(request, exc.mensaje)
            return redirect("diagramas:lista")


@method_decorator(login_required, name="dispatch")
class AlternarPlantillaView(View):
    def post(self, request, diagrama_id):
        try:
            diagrama = GestionarDiagramasService().alternar_plantilla(request.user, diagrama_id)
            estado = "marcado como plantilla" if diagrama.es_plantilla else "quitado de plantillas"
            messages.success(request, f"«{diagrama.titulo}» {estado}.")
        except ErrorDiagramas as exc:
            messages.error(request, exc.mensaje)
        return redirect("diagramas:lista")


@method_decorator(login_required, name="dispatch")
class EliminarDiagramaView(View):
    def post(self, request, diagrama_id):
        try:
            GestionarDiagramasService().eliminar(request.user, diagrama_id)
            messages.success(request, "Diagrama eliminado correctamente.")
        except ErrorDiagramas as exc:
            messages.error(request, exc.mensaje)
        return redirect("diagramas:lista")
