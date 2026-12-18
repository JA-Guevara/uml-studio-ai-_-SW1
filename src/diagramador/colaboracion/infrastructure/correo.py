"""Envío opcional de correos de invitación (SMTP real cuando EMAIL_HOST está configurado)."""
from __future__ import annotations

import logging

from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def smtp_configurado() -> bool:
    if getattr(settings, "SMTP_CONFIGURADO", False):
        return True
    mailers = getattr(settings, "MAILERS", {}) or {}
    cfg = mailers.get("default") or {}
    return "smtp" in (cfg.get("BACKEND") or "").lower() and bool((cfg.get("OPTIONS") or {}).get("host"))


def enviar_correo_invitacion(
    *,
    correo_destino: str,
    titulo_diagrama: str,
    nombre_remitente: str,
    rol: str,
    mensaje: str,
    url_invitacion: str,
) -> tuple[bool, str]:
    """Envía el correo de invitación si hay SMTP configurado (o backend locmem en pruebas).

    Devuelve `(enviado, motivo)`. Nunca propaga errores de red para no bloquear la invitación en BD.
    """
    mailers = getattr(settings, "MAILERS", {}) or {}
    backend_actual = (
        (mailers.get("default") or {}).get("BACKEND")
        or getattr(settings, "EMAIL_BACKEND", "")
        or ""
    )
    es_locmem = "locmem" in backend_actual
    if not smtp_configurado() and not es_locmem:
        return False, "sin_smtp"

    asunto = f"{nombre_remitente} te invitó a colaborar en «{titulo_diagrama}»"
    cuerpo_lineas = [
        "Hola,",
        "",
        f"{nombre_remitente} te invitó a colaborar en el diagrama UML «{titulo_diagrama}» con el rol de {rol.title()}.",
    ]
    if mensaje:
        cuerpo_lineas.extend(["", f"Mensaje: «{mensaje}»"])
    cuerpo_lineas.extend(
        [
            "",
            "Abre este enlace para aceptar o rechazar la invitación:",
            url_invitacion,
            "",
            "Si todavía no tienes cuenta, regístrate con este mismo correo y verás la invitación al instante.",
        ]
    )
    try:
        enviados = send_mail(
            subject=asunto,
            message="\n".join(cuerpo_lineas),
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@diagramador.local"),
            recipient_list=[correo_destino],
            fail_silently=False,
        )
        return bool(enviados), "enviado" if enviados else "no_enviado"
    except Exception as exc:
        logger.warning("No se pudo enviar correo de invitación a %s: %s", correo_destino, exc)
        return False, "error_smtp"
