"""API pública de autenticacion (PAQ-01): ÚNICA puerta para otras apps.

Otras apps solo importan este módulo, nunca los modelos ni los servicios internos.
"""
from __future__ import annotations

from collections.abc import Iterable

from django.contrib.auth import get_user_model

from diagramador.autenticacion.domain.errores import (
    AccesoBloqueado,
    CredencialesInvalidas,
    ErrorAutenticacion,
)
from diagramador.autenticacion.domain.reglas import normalizar_correo
from diagramador.autenticacion.features.gestionar_usuarios import services as usuarios_services
from diagramador.autenticacion.features.iniciar_sesion.services import AutenticacionService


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


def buscar_usuarios_registrados(termino: str, *, excluir_id=None, limite: int = 8) -> list[dict]:
    return usuarios_services.buscar_usuarios_activos(termino, excluir_id=excluir_id, limite=limite)


def listar_usuarios_plataforma(busqueda: str = "") -> list[dict]:
    return usuarios_services.listar_usuarios_plataforma(busqueda=busqueda)


def resumen_usuarios_plataforma() -> dict:
    return usuarios_services.resumen_usuarios_plataforma()


def crear_usuario_plataforma(*, nombre: str, correo: str, password: str, es_admin: bool = False) -> dict:
    return usuarios_services.crear_usuario_desde_admin(
        nombre=nombre, correo=correo, password=password, es_admin=es_admin
    )


def actualizar_usuario_plataforma(
    actor,
    usuario_id,
    *,
    alternar_admin: bool = False,
    alternar_activo: bool = False,
) -> dict:
    return usuarios_services.actualizar_usuario_desde_admin(
        actor, usuario_id, alternar_admin=alternar_admin, alternar_activo=alternar_activo
    )


def verificar_credenciales(correo: str, password: str, *, request=None):
    """Autentica correo y contraseña aplicando el mismo bloqueo por intentos fallidos que la web."""
    correo_normalizado = normalizar_correo(correo)
    return AutenticacionService().autenticar(request, correo_normalizado, password)


__all__ = [
    "AccesoBloqueado",
    "CredencialesInvalidas",
    "ErrorAutenticacion",
    "actualizar_usuario_plataforma",
    "buscar_por_correo",
    "buscar_usuarios_registrados",
    "cambiar_password_propio",
    "crear_usuario_plataforma",
    "datos_publicos",
    "listar_datos_publicos",
    "listar_usuarios_plataforma",
    "obtener_usuario",
    "resumen_usuarios_plataforma",
    "verificar_credenciales",
]


def cambiar_password_propio(usuario, actual: str, nueva: str, *, request=None) -> None:
    """Valida la contraseña actual con el mismo limitador y las políticas de Django."""
    from diagramador.autenticacion.features.cambiar_password.services import cambiar_password

    cambiar_password(usuario, actual, nueva, request=request)
