"""Adaptador opcional de Web Push (VAPID) con degradación segura."""
from __future__ import annotations

import json
import logging

from django.conf import settings

from diagramador.colaboracion.infrastructure.models import SuscripcionPush

logger = logging.getLogger(__name__)


def push_habilitado() -> bool:
    return bool(
        getattr(settings, "VAPID_PUBLIC_KEY", "")
        and getattr(settings, "VAPID_PRIVATE_KEY", "")
    )


def enviar_push_usuario(usuario_id, titulo: str, cuerpo: str, enlace: str = "") -> int:
    """Envía notificación Web Push a las suscripciones activas del usuario si VAPID está listo."""
    if not push_habilitado():
        return 0
    try:
        from pywebpush import webpush
    except Exception:
        return 0

    enviados = 0
    payload = json.dumps({"title": titulo, "body": cuerpo, "url": enlace}, ensure_ascii=False)
    for sub in SuscripcionPush.objects.filter(usuario_id=usuario_id, activa=True):
        try:
            webpush(
                subscription_info={
                    "endpoint": sub.endpoint,
                    "keys": {"p256dh": sub.p256dh, "auth": sub.auth},
                },
                data=payload,
                vapid_private_key=settings.VAPID_PRIVATE_KEY,
                vapid_claims={"sub": settings.VAPID_SUBJECT},
                ttl=1800,
            )
            enviados += 1
        except Exception as exc:
            logger.debug("Web Push omitido para suscripción %s: %s", sub.id, exc)
    return enviados
