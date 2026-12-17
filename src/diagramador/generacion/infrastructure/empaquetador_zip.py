"""Empaquetador ZIP determinista en memoria con manifiesto de trazabilidad."""
from __future__ import annotations

import io
import json
import zipfile

from diagramador.generacion.domain.contratos import ArchivoGenerado, PlanGeneracion


def empaquetar_zip(archivos: list[ArchivoGenerado], plan: PlanGeneracion, tipo: str) -> bytes:
    buffer = io.BytesIO()
    manifiesto = {
        "proyecto": plan.titulo,
        "slug": plan.slug,
        "tipo": tipo,
        "canonical_hash": plan.canonical_hash,
        "total_archivos": len(archivos),
        "entidades": [e.nombre for e in plan.entidades],
        "tema_flutter": plan.tema.model_dump(),
        "wcag": plan.wcag,
    }
    with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for arch in archivos:
            zf.writestr(arch.ruta, arch.contenido.encode("utf-8"))
        zf.writestr(
            "MANIFIESTO_GENERACION.json",
            json.dumps(manifiesto, ensure_ascii=False, indent=2).encode("utf-8"),
        )
    return buffer.getvalue()
