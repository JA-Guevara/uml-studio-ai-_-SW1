"""Observador proactivo de la IA: detecta problemas tras N cambios y aconseja al equipo."""
from __future__ import annotations

import logging

from django.conf import settings
from django.core.cache import cache

from diagramador.asistente_ia.infrastructure.models import MensajeAsistente
from diagramador.asistente_ia.infrastructure.rag import indexar_resumen_diagrama
from diagramador.diagramas import api as diagramas_api

logger = logging.getLogger(__name__)


def _al_modificar_diagrama_ia(sender, **kwargs) -> None:
    diagrama_id = kwargs.get("diagrama_id")
    if not diagrama_id:
        return
    modelo = kwargs.get("modelo")
    if modelo:
        try:
            resumen = diagramas_api.obtener_diagrama_resumen(diagrama_id)
            if resumen:
                indexar_resumen_diagrama(str(diagrama_id), resumen["titulo"], modelo)
        except Exception:
            pass

    if not getattr(settings, "IA_PROACTIVA_ACTIVA", True):
        return
    if kwargs.get("origen") == "ia":
        return

    clave_contador = f"diagramador:ia_proactiva:contador:{diagrama_id}"
    clave_cooldown = f"diagramador:ia_proactiva:cooldown:{diagrama_id}"
    if cache.get(clave_cooldown):
        return

    min_cambios = int(getattr(settings, "IA_PROACTIVA_MIN_CAMBIOS", 5))
    actual = int(cache.get(clave_contador) or 0) + 1
    if actual < min_cambios:
        cache.set(clave_contador, actual, timeout=3600)
        return

    cache.set(clave_contador, 0, timeout=3600)
    cooldown = int(getattr(settings, "IA_PROACTIVA_COOLDOWN_SEGUNDOS", 120))
    cache.set(clave_cooldown, True, timeout=cooldown)

    try:
        validacion = diagramas_api.validar_modelo_actual(diagrama_id)
        hallazgos = validacion.get("hallazgos") or []
        if not hallazgos:
            return
        top = hallazgos[:3]
        bullets = "\n".join(f"• {h['mensaje']} ({h['sugerencia']})" for h in top)
        MensajeAsistente.objects.create(
            diagrama_id=diagrama_id,
            rol=MensajeAsistente.ROL_ASISTENTE,
            contenido=(
                f"Observación proactiva del equipo IA (calidad actual: {validacion['puntaje']}/100):\n"
                f"{bullets}"
            ),
            motor="ia-proactiva",
            intencion="review_model",
            proactivo=True,
        )
    except Exception as exc:
        logger.debug("Aviso proactivo IA omitido: %s", exc)


def conectar_receptores_ia() -> None:
    diagramas_api.diagrama_modificado.connect(
        _al_modificar_diagrama_ia, dispatch_uid="asistente_ia_observador_proactivo"
    )
