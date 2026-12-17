"""Servicios de preflight, vista previa y generación ZIP de Spring Boot y Full-Stack."""
from __future__ import annotations

import re

from diagramador.colaboracion import api as colaboracion_api
from diagramador.diagramas import api as diagramas_api
from diagramador.generacion.domain.contratos import OpcionesGeneracion, PlanGeneracion
from diagramador.generacion.domain.errores import (
    ModeloInvalidoParaGenerar,
    PermisoGeneracionDenegado,
)
from diagramador.generacion.domain.plan_generacion import construir_plan_generacion
from diagramador.generacion.domain.tema_flutter import PRESETS_TEMA_FLUTTER
from diagramador.generacion.infrastructure.empaquetador_zip import empaquetar_zip
from diagramador.generacion.infrastructure.models import ArtefactoGenerado
from diagramador.generacion.infrastructure.renderizador import (
    renderizar_backend_springboot,
    renderizar_movil_flutter,
)


def _construir_opciones(slug: str, params: dict | None = None) -> OpcionesGeneracion:
    p = params or {}
    slug_limpio = re.sub(r"[^a-z0-9_]", "_", (slug or "app").lower()).strip("_") or "app"
    if slug_limpio[0].isdigit():
        slug_limpio = f"app_{slug_limpio}"
    paquete_java = (p.get("paquete_java") or f"com.diagramador.{slug_limpio.replace('_', '')[:20]}").strip()
    artefacto = (p.get("nombre_artefacto") or f"{slug[:32]}-backend").strip()
    paquete_flutter = re.sub(r"[^a-z0-9_]", "_", (p.get("nombre_paquete_flutter") or f"app_{slug_limpio[:24]}").lower())
    try:
        puerto = int(p.get("puerto_servidor") or 8080)
    except (TypeError, ValueError):
        puerto = 8080
    return OpcionesGeneracion(
        paquete_java=paquete_java,
        nombre_artefacto=artefacto,
        puerto_servidor=puerto,
        nombre_paquete_flutter=paquete_flutter,
    )


def preparar_plan_para_usuario(usuario, diagrama_id, params: dict | None = None) -> tuple[dict, PlanGeneracion]:
    resumen = diagramas_api.obtener_diagrama_resumen(diagrama_id)
    if not resumen:
        raise PermisoGeneracionDenegado("El diagrama solicitado no existe.")
    if not colaboracion_api.puede_ver(usuario.id, diagrama_id):
        raise PermisoGeneracionDenegado("No tienes acceso a este diagrama.")
    modelo = diagramas_api.obtener_modelo(diagrama_id)
    tema = diagramas_api.obtener_tema_flutter(diagrama_id)
    opts = _construir_opciones(resumen["slug"], params)
    plan = construir_plan_generacion(
        modelo,
        titulo=resumen["titulo"],
        slug=resumen["slug"],
        opciones=opts,
        tema_raw=tema,
    )
    return resumen, plan


def obtener_contexto_panel(usuario, diagrama_id) -> dict:
    resumen, plan = preparar_plan_para_usuario(usuario, diagrama_id)
    archivos_backend = renderizar_backend_springboot(plan, prefijo="backend-springboot/")
    archivos_movil = renderizar_movil_flutter(plan, prefijo="app-flutter/")
    todos = archivos_backend + archivos_movil
    historial = list(ArtefactoGenerado.objects.filter(diagrama_id=diagrama_id)[:8])
    return {
        "diagrama": resumen,
        "puede_editar": colaboracion_api.puede_editar(usuario.id, diagrama_id),
        "plan": plan,
        "presets": PRESETS_TEMA_FLUTTER,
        "archivos": [{"ruta": a.ruta, "categoria": a.categoria, "contenido": a.contenido} for a in todos],
        "historial": historial,
    }


def generar_zip_backend(usuario, diagrama_id, params: dict | None = None) -> tuple[bytes, str]:
    resumen, plan = preparar_plan_para_usuario(usuario, diagrama_id, params)
    if plan.tiene_errores_bloqueantes:
        raise ModeloInvalidoParaGenerar("Corrige los errores bloqueantes antes de generar código.")
    archivos = renderizar_backend_springboot(plan)
    contenido = empaquetar_zip(archivos, plan, tipo=ArtefactoGenerado.TIPO_BACKEND)
    ArtefactoGenerado.objects.create(
        diagrama_id=diagrama_id,
        generado_por_id=usuario.id,
        tipo=ArtefactoGenerado.TIPO_BACKEND,
        canonical_hash=plan.canonical_hash,
        total_archivos=len(archivos),
        tamano_bytes=len(contenido),
    )
    return contenido, f"{resumen['slug']}-springboot.zip"


def generar_zip_fullstack(usuario, diagrama_id, params: dict | None = None) -> tuple[bytes, str]:
    resumen, plan = preparar_plan_para_usuario(usuario, diagrama_id, params)
    if plan.tiene_errores_bloqueantes:
        raise ModeloInvalidoParaGenerar("Corrige los errores bloqueantes antes de generar código.")
    archivos = renderizar_backend_springboot(plan, prefijo="backend-springboot/") + renderizar_movil_flutter(
        plan, prefijo="app-flutter/"
    )
    contenido = empaquetar_zip(archivos, plan, tipo=ArtefactoGenerado.TIPO_FULLSTACK)
    ArtefactoGenerado.objects.create(
        diagrama_id=diagrama_id,
        generado_por_id=usuario.id,
        tipo=ArtefactoGenerado.TIPO_FULLSTACK,
        canonical_hash=plan.canonical_hash,
        total_archivos=len(archivos),
        tamano_bytes=len(contenido),
    )
    return contenido, f"{resumen['slug']}-fullstack.zip"
