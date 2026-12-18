"""Servicios de estado en tiempo real (presencia en sala y bloqueos por elemento)."""
from __future__ import annotations

from diagramador.colaboracion import api as colab_api
from diagramador.colaboracion.domain.reglas import color_para_usuario
from diagramador.colaboracion.infrastructure import bloqueos as gestor_bloqueos


def verificar_acceso_ws(usuario, diagrama_id: str) -> str | None:
    if not usuario or not getattr(usuario, "is_authenticated", False):
        return None
    return colab_api.rol_de(usuario.id, diagrama_id)


def registrar_presencia(
    diagrama_id: str,
    usuario,
    rol: str,
    *,
    channel_name: str = "",
) -> list[dict]:
    uid = str(usuario.id)
    datos = {
        "usuario_id": uid,
        "nombre": getattr(usuario, "nombre", "") or getattr(usuario, "correo", "Usuario"),
        "rol": rol,
        "color": color_para_usuario(uid),
    }
    return gestor_bloqueos.registrar_canal_presencia(
        diagrama_id,
        channel_name or uid,
        datos,
    )


def eliminar_presencia(
    diagrama_id: str,
    usuario_id: str,
    *,
    channel_name: str = "",
) -> list[dict]:
    return gestor_bloqueos.eliminar_canal_presencia(
        diagrama_id,
        channel_name or str(usuario_id),
        usuario_id_fallback=str(usuario_id),
    )


def obtener_presencia(diagrama_id: str) -> list[dict]:
    return gestor_bloqueos.listar_presencia_activa(diagrama_id)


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
