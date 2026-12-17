"""API pública de generacion (PAQ-06)."""
from __future__ import annotations

from diagramador.generacion.domain.plan_generacion import construir_plan_generacion
from diagramador.generacion.infrastructure.renderizador import (
    renderizar_backend_springboot,
    renderizar_movil_flutter,
)


def previsualizar_archivos_modelo(modelo: dict, titulo: str, slug: str, tema_raw: dict | None = None) -> dict:
    plan = construir_plan_generacion(modelo, titulo=titulo, slug=slug, tema_raw=tema_raw)
    backend = renderizar_backend_springboot(plan, prefijo="backend-springboot/")
    movil = renderizar_movil_flutter(plan, prefijo="app-flutter/")
    return {
        "canonical_hash": plan.canonical_hash,
        "archivos": [{"ruta": a.ruta, "categoria": a.categoria, "contenido": a.contenido} for a in backend + movil],
    }
