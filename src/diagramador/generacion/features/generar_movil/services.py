"""Servicios para guardar estilos ThemeV2 y generar la app móvil Flutter offline + voz."""
from __future__ import annotations

from diagramador.colaboracion import api as colaboracion_api
from diagramador.diagramas import api as diagramas_api
from diagramador.generacion.domain.errores import (
    ModeloInvalidoParaGenerar,
    PermisoGeneracionDenegado,
)
from diagramador.generacion.domain.tema_flutter import (
    auditar_accesibilidad_tema,
    normalizar_tema_flutter,
)
from diagramador.generacion.features.generar_backend.services import (
    preparar_plan_para_usuario,
)
from diagramador.generacion.infrastructure.empaquetador_zip import empaquetar_zip
from diagramador.generacion.infrastructure.models import ArtefactoGenerado
from diagramador.generacion.infrastructure.renderizador import renderizar_movil_flutter


def guardar_estilos_flutter(usuario, diagrama_id, tema_raw: dict) -> dict:
    resumen = diagramas_api.obtener_diagrama_resumen(diagrama_id)
    if not resumen or not colaboracion_api.puede_editar(usuario.id, diagrama_id):
        raise PermisoGeneracionDenegado("Solo editores y propietarios pueden guardar estilos Flutter.")
    tema = normalizar_tema_flutter(tema_raw, titulo_diagrama=resumen["titulo"])
    wcag = auditar_accesibilidad_tema(tema)
    guardado = diagramas_api.guardar_tema_flutter(diagrama_id, tema.model_dump(), usuario_id=usuario.id)
    return {"tema": guardado, "wcag": wcag}


def generar_zip_movil(usuario, diagrama_id, params: dict | None = None) -> tuple[bytes, str]:
    resumen, plan = preparar_plan_para_usuario(usuario, diagrama_id, params)
    if plan.tiene_errores_bloqueantes:
        raise ModeloInvalidoParaGenerar("Corrige los errores bloqueantes antes de generar la app Flutter.")
    archivos = renderizar_movil_flutter(plan)
    contenido = empaquetar_zip(archivos, plan, tipo=ArtefactoGenerado.TIPO_MOVIL)
    ArtefactoGenerado.objects.create(
        diagrama_id=diagrama_id,
        generado_por_id=usuario.id,
        tipo=ArtefactoGenerado.TIPO_MOVIL,
        canonical_hash=plan.canonical_hash,
        total_archivos=len(archivos),
        tamano_bytes=len(contenido),
    )
    return contenido, f"{plan.opciones.nombre_artefacto}-flutter.zip"
