"""API pública de autenticacion (PAQ-01): ÚNICA puerta para otras apps.

Otras apps solo importan este módulo, nunca los modelos ni los servicios internos.
"""
from __future__ import annotations

from collections.abc import Iterable

from django.contrib.auth import get_user_model

from diagramador.autenticacion.domain.reglas_registro import normalizar_correo


def obtener_usuario(usuario_id):
    """Devuelve el usuario activo con ese id, o None si no existe."""
    if not usuario_id:
        return None
    modelo = get_user_model()
    return modelo.objects.filter(pk=usuario_id, is_active=True).first()


def buscar_por_correo(correo: str):
    """Busca un usuario activo por correo normalizado, o devuelve None."""
    correo_normalizado = normalizar_correo(correo)
    if not correo_normalizado:
        return None
    modelo = get_user_model()
    return modelo.objects.filter(correo=correo_normalizado, is_active=True).first()


def datos_publicos(usuario) -> dict:
    """Datos que otras apps pueden mostrar de un usuario (sin datos sensibles)."""
    if usuario is None:
        return {"id": "", "nombre": "Sistema", "correo": ""}
    return {"id": str(usuario.pk), "nombre": usuario.nombre, "correo": usuario.correo}


def listar_datos_publicos(usuario_ids: Iterable) -> dict[str, dict]:
    """Resuelve datos públicos de varios usuarios en una sola consulta."""
    ids_limpios = [uid for uid in set(usuario_ids) if uid]
    if not ids_limpios:
        return {}
    modelo = get_user_model()
    return {
        str(u.pk): datos_publicos(u)
        for u in modelo.objects.filter(pk__in=ids_limpios)
    }
