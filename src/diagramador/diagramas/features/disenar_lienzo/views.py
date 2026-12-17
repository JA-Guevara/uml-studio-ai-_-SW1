"""Presentación de disenar_lienzo (CU05): solo llama a services.py."""
from __future__ import annotations

import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils.decorators import method_decorator
from django.views import View

from diagramador.diagramas.domain.errores import ConflictoRevision, ErrorDiagramas

from .services import DisenarLienzoService


def _respuesta_error_diagrama(exc: ErrorDiagramas) -> JsonResponse:
    cuerpo = {"codigo": exc.codigo, "mensaje": exc.mensaje}
    if isinstance(exc, ConflictoRevision):
        cuerpo["revision_actual"] = getattr(exc, "revision_actual", None)
        cuerpo["modelo_actual"] = getattr(exc, "modelo_actual", None)
    return JsonResponse(cuerpo, status=exc.estado_http)


def _json_objeto(request):
    cuerpo = json.loads(request.body.decode("utf-8") or "{}")
    if not isinstance(cuerpo, dict):
        raise ValueError("El cuerpo debe ser un objeto JSON.")
    return cuerpo


@method_decorator(login_required, name="dispatch")
class EditorLienzoView(View):
    def get(self, request, slug: str):
        try:
            datos = DisenarLienzoService().obtener_para_editor(request.user, slug)
        except ErrorDiagramas as exc:
            messages.error(request, exc.mensaje)
            return redirect("diagramas:lista")
        return render(
            request,
            "diagramas/lienzo.html",
            {
                "diagrama": datos["diagrama"],
                "rol": datos["rol"],
                "puede_editar": datos["puede_editar"],
                "modelo_json": datos["modelo"],
                "validacion_json": datos["validacion"],
                "bloqueos_json": datos["bloqueos"],
                "usuario_actual_json": {"id": str(request.user.pk), "nombre": request.user.nombre},
            },
        )


@method_decorator(login_required, name="dispatch")
class LienzoApiView(View):
    def get(self, request, diagrama_id):
        try:
            datos = DisenarLienzoService().obtener_modelo_json(request.user, diagrama_id)
            return JsonResponse(datos)
        except ErrorDiagramas as exc:
            return _respuesta_error_diagrama(exc)

    def put(self, request, diagrama_id):
        try:
            cuerpo = _json_objeto(request)
        except (ValueError, UnicodeError):
            return JsonResponse(
                {"codigo": "JSON_INVALIDO", "mensaje": "El cuerpo debe ser JSON válido."},
                status=400,
            )
        modelo = cuerpo.get("modelo", cuerpo)
        resumen = str(cuerpo.get("resumen", "Actualizó el lienzo UML"))
        elemento_id = cuerpo.get("elemento_id")
        revision_esperada = cuerpo.get("revision_esperada")
        try:
            resultado = DisenarLienzoService().guardar_lienzo(
                request.user,
                diagrama_id,
                modelo,
                resumen=resumen,
                elemento_id=elemento_id,
                revision_esperada=revision_esperada,
            )
            return JsonResponse(resultado)
        except ErrorDiagramas as exc:
            return _respuesta_error_diagrama(exc)
        except (ValueError, TypeError):
            return JsonResponse({"codigo": "MODELO_UML_INVALIDO", "mensaje": "Datos de edición inválidos."}, status=400)

    def patch(self, request, diagrama_id):
        try:
            cuerpo = _json_objeto(request)
        except (ValueError, UnicodeError):
            return JsonResponse(
                {"codigo": "JSON_INVALIDO", "mensaje": "El cuerpo debe ser JSON válido."},
                status=400,
            )
        try:
            resultado = DisenarLienzoService().aplicar_operacion_elemento(
                request.user,
                diagrama_id,
                operacion=str(cuerpo.get("operacion") or ""),
                elemento_id=cuerpo.get("elemento_id"),
                datos=cuerpo.get("datos") or {},
                revision_esperada=cuerpo.get("revision_esperada"),
            )
            return JsonResponse(resultado)
        except ErrorDiagramas as exc:
            return _respuesta_error_diagrama(exc)
        except (ValueError, TypeError):
            return JsonResponse({"codigo": "MODELO_UML_INVALIDO", "mensaje": "Datos de edición inválidos."}, status=400)


@method_decorator(login_required, name="dispatch")
class ValidarLienzoApiView(View):
    def post(self, request, diagrama_id):
        try:
            return JsonResponse(DisenarLienzoService().validar(request.user, diagrama_id))
        except ErrorDiagramas as exc:
            return _respuesta_error_diagrama(exc)


@method_decorator(login_required, name="dispatch")
class EspecificacionMetodoApiView(View):
    def put(self, request, diagrama_id, clase_id: str, metodo_id: str):
        try:
            cuerpo = json.loads(request.body.decode("utf-8") or "{}")
        except json.JSONDecodeError:
            return JsonResponse({"codigo": "JSON_INVALIDO", "mensaje": "JSON inválido."}, status=400)
        try:
            res = DisenarLienzoService().guardar_especificacion_metodo(
                request.user, diagrama_id, clase_id, metodo_id, cuerpo
            )
            return JsonResponse(res)
        except ErrorDiagramas as exc:
            return _respuesta_error_diagrama(exc)
