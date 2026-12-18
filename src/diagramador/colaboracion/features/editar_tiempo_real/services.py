"""Servicios de estado en tiempo real (presencia en sala y bloqueos por elemento)."""
from __future__ import annotations

from django.core.cache import cache

from diagramador.colaboracion import api as colab_api
from diagramador.colaboracion.domain.reglas import color_para_usuario
from diagramador.colaboracion.infrastructure import bloqueos as gestor_bloqueos


def _clave_presencia(diagrama_id: str) -> str:
    return f"diagramador:presencia:{diagrama_id}"


def verificar_acceso_ws(usuario, diagrama_id: str) -> str | None:
    if not usuario or not getattr(usuario, "is_authenticated", False):
        return None
    return colab_api.rol_de(usuario.id, diagrama_id)


def registrar_presencia(diagrama_id: str, usuario, rol: str) -> list[dict]:
    clave = _clave_presencia(diagrama_id)
    mapa: dict[str, dict] = cache.get(clave) or {}
    uid = str(usuario.id)
    mapa[uid] = {
        "usuario_id": uid,
        "nombre": getattr(usuario, "nombre", "") or getattr(usuario, "correo", "Usuario"),
        "rol": rol,
        "color": color_para_usuario(uid),
    }
    cache.set(clave, mapa, timeout=3600)
    return list(mapa.values())


def eliminar_presencia(diagrama_id: str, usuario_id: str) -> list[dict]:
    clave = _clave_presencia(diagrama_id)
    mapa: dict[str, dict] = cache.get(clave) or {}
    mapa.pop(str(usuario_id), None)
    cache.set(clave, mapa, timeout=3600)
    return list(mapa.values())


def obtener_presencia(diagrama_id: str) -> list[dict]:
    mapa: dict[str, dict] = cache.get(_clave_presencia(diagrama_id)) or {}
    return list(mapa.values())


def intentar_bloquear(diagrama_id: str, elemento_id: str, usuario) -> tuple[bool, dict]:
    nombre = getattr(usuario, "nombre", "") or getattr(usuario, "correo", "Usuario")
    uid = str(usuario.id)
    return gestor_bloqueos.adquirir_bloqueo(
        diagrama_id,
        elemento_id,
        uid,
        nombre,
        color=color_para_usuario(uid),
    )


def desbloquear(diagrama_id: str, elemento_id: str, usuario_id: str) -> bool:
    return gestor_bloqueos.liberar_bloqueo(diagrama_id, elemento_id, usuario_id=str(usuario_id))


def liberar_al_desconectar(diagrama_id: str, usuario_id: str) -> list[str]:
    return gestor_bloqueos.liberar_todos_de_usuario(diagrama_id, str(usuario_id))


def snapshot_bloqueos(diagrama_id: str) -> dict[str, dict]:
    return gestor_bloqueos.listar_bloqueos(diagrama_id)
