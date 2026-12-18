"""Servicios de preflight, vista previa y generación ZIP de Spring Boot y Full-Stack."""
from __future__ import annotations

import re

from diagramador.colaboracion import api as colaboracion_api
from diagramador.diagramas import api as diagramas_api
from diagramador.generacion.domain.contratos import OpcionesGeneracion, PlanGeneracion
from diagramador.generacion.domain.ddl_postgres import (
    auditar_normalizacion_sql,
    generar_ddl_postgresql,
)
from diagramador.generacion.domain.errores import (
    ModeloInvalidoParaGenerar,
    PermisoGeneracionDenegado,
)
from diagramador.generacion.domain.plan_generacion import (
    construir_plan_generacion,
    opciones_desde_titulo,
)
from diagramador.generacion.domain.tema_flutter import PRESETS_TEMA_FLUTTER
from diagramador.generacion.infrastructure.empaquetador_zip import empaquetar_zip
from diagramador.generacion.infrastructure.models import ArtefactoGenerado
from diagramador.generacion.infrastructure.renderizador import (
    renderizar_backend_springboot,
    renderizar_movil_flutter,
)


def _construir_opciones(titulo: str, slug: str, params: dict | None = None) -> OpcionesGeneracion:
    base = opciones_desde_titulo(titulo, slug)
    p = params or {}
    paquete_java = (p.get("paquete_java") or base.paquete_java).strip()
    artefacto = re.sub(r"[^a-z0-9-]+", "-", (p.get("nombre_artefacto") or base.nombre_artefacto).strip().lower()).strip("-") or base.nombre_artefacto
    paquete_flutter_raw = re.sub(
        r"[^a-z0-9_]", "_", (p.get("nombre_paquete_flutter") or base.nombre_paquete_flutter).strip().lower()
    ).strip("_")
    if not paquete_flutter_raw or not paquete_flutter_raw[0].isalpha():
        paquete_flutter = base.nombre_paquete_flutter
    else:
        paquete_flutter = paquete_flutter_raw
    try:
        puerto = int(p.get("puerto_servidor") or base.puerto_servidor)
        if not (1024 <= puerto <= 65535):
            puerto = base.puerto_servidor
    except (TypeError, ValueError):
        puerto = base.puerto_servidor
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
    opts = _construir_opciones(resumen["titulo"], resumen["slug"], params)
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
    ddl_sql = generar_ddl_postgresql(plan)
    normalizacion = auditar_normalizacion_sql(plan)
    return {
        "diagrama": resumen,
        "puede_editar": colaboracion_api.puede_editar(usuario.id, diagrama_id),
        "plan": plan,
        "presets": PRESETS_TEMA_FLUTTER,
        "archivos": [{"ruta": a.ruta, "categoria": a.categoria, "contenido": a.contenido} for a in todos],
        "historial": historial,
        "ddl_sql": ddl_sql,
        "normalizacion": normalizacion,
    }


def generar_archivo_ddl_sql(usuario, diagrama_id, params: dict | None = None) -> tuple[bytes, str]:
    _, plan = preparar_plan_para_usuario(usuario, diagrama_id, params)
    sql = generar_ddl_postgresql(plan)
    return sql.encode("utf-8"), f"{plan.opciones.nombre_artefacto}-postgresql.sql"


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
    return contenido, f"{plan.opciones.nombre_artefacto}-springboot.zip"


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
    return contenido, f"{plan.opciones.nombre_artefacto}-fullstack.zip"
