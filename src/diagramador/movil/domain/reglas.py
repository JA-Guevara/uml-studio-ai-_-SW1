"""Reglas puras de tokens móviles y sincronización incremental (?desde=)."""
from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from diagramador.movil.domain.errores import ParametroMovilInvalido

DIAS_VIGENCIA_DEFECTO = 30


def generar_token_crudo() -> str:
    """Genera un token opaco de alta entropía (384 bits)."""
    return secrets.token_urlsafe(48)


def hash_token(token_crudo: str) -> str:
    """Calcula el hash SHA-256 hex (64 caracteres) que se persiste en la base de datos."""
    return hashlib.sha256((token_crudo or "").encode("utf-8")).hexdigest()


def calcular_vencimiento(ahora: datetime, dias: int = DIAS_VIGENCIA_DEFECTO) -> datetime:
    dias_seguros = max(1, min(int(dias), 365))
    return ahora + timedelta(days=dias_seguros)


def token_esta_vigente(*, expira_en: datetime, revocado: bool, ahora: datetime) -> bool:
    if revocado:
        return False
    return expira_en > ahora


def normalizar_dispositivo(dispositivo: str | None) -> str:
    limpio = " ".join((dispositivo or "").split())
    return limpio[:120] or "Cliente móvil"


def extraer_token_bearer(cabecera: str | None) -> str | None:
    """Extrae el token desde `Authorization: Bearer <token>`."""
    if not cabecera:
        return None
    partes = cabecera.strip().split(None, 1)
    if len(partes) != 2 or partes[0].lower() != "bearer":
        return None
    token = partes[1].strip()
    return token or None


def parsear_fecha_iso(valor: str | None) -> datetime | None:
    """Convierte una fecha ISO 8601 (con o sin 'Z') a datetime aware en UTC."""
    texto = (valor or "").strip()
    if not texto:
        return None
    if texto.endswith(("Z", "z")):
        texto = texto[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(texto)
    except ValueError as exc:
        raise ParametroMovilInvalido("El parámetro 'desde' debe ser una fecha ISO 8601 válida.") from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def filtrar_por_desde(items: list[dict], campo_fecha: str, desde: datetime | None) -> list[dict]:
    """Filtra listas de dicts dejando solo elementos posteriores a `desde` (caché incremental)."""
    if desde is None:
        return list(items)
    filtrados: list[dict] = []
    for item in items:
        crudo = item.get(campo_fecha)
        if not crudo:
            continue
        try:
            fecha_item = parsear_fecha_iso(str(crudo))
        except ParametroMovilInvalido:
            continue
        if fecha_item is not None and fecha_item > desde:
            filtrados.append(item)
    return filtrados
