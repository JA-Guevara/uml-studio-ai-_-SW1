"""Tokens seguros para invitaciones y enlaces compartidos."""
from __future__ import annotations

import secrets


def _generar_token_seguro() -> str:
    return secrets.token_urlsafe(24)
