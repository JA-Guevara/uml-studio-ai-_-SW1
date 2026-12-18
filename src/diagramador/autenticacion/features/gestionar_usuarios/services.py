"""Servicios de gestión y búsqueda de usuarios de la plataforma (PAQ-01)."""
from __future__ import annotations

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Q

from diagramador.autenticacion.domain.errores import CorreoYaRegistrado, ErrorAutenticacion
from diagramador.autenticacion.domain.reglas import LONGITUD_MAX_CORREO, normalizar_correo, validar_nombre


def _serializar_usuario_publico(usuario) -> dict:
    return {
        "id": str(usuario.pk),
        "nombre": usuario.nombre,
        "correo": usuario.correo,
        "es_admin": bool(usuario.is_staff or usuario.is_superuser),
        "activo": bool(usuario.is_active),
        "fecha_registro": usuario.fecha_registro,
    }


def buscar_usuarios_activos(termino: str, *, excluir_id=None, limite: int = 8) -> list[dict]:
    """Busca usuarios activos por nombre o correo para invitar a un diagrama sin depender de SMTP."""
    modelo = get_user_model()
    qs = modelo.objects.filter(is_active=True)
    if excluir_id:
        qs = qs.exclude(pk=excluir_id)
    texto = (termino or "").strip()
    if texto:
        qs = qs.filter(Q(nombre__icontains=texto) | Q(correo__icontains=texto))
    qs = qs.order_by("nombre", "correo")[: max(1, min(20, limite))]
    return [
        {
            "id": str(u.pk),
            "nombre": u.nombre,
            "correo": u.correo,
            "es_admin": bool(u.is_staff or u.is_superuser),
        }
        for u in qs
    ]


def listar_usuarios_plataforma(busqueda: str = "") -> list[dict]:
    modelo = get_user_model()
    qs = modelo.objects.all()
    texto = (busqueda or "").strip()
    if texto:
        qs = qs.filter(Q(nombre__icontains=texto) | Q(correo__icontains=texto))
    qs = qs.order_by("-is_superuser", "-is_staff", "-fecha_registro")
    return [_serializar_usuario_publico(u) for u in qs]


def resumen_usuarios_plataforma() -> dict:
    modelo = get_user_model()
    total = modelo.objects.count()
    activos = modelo.objects.filter(is_active=True).count()
    admins = modelo.objects.filter(Q(is_staff=True) | Q(is_superuser=True)).count()
    return {"total": total, "activos": activos, "administradores": admins}


def crear_usuario_desde_admin(
    *,
    nombre: str,
    correo: str,
    password: str,
    es_admin: bool = False,
) -> dict:
    nombre_limpio = validar_nombre(nombre)
    correo_limpio = normalizar_correo(correo)
    if not correo_limpio or len(correo_limpio) > LONGITUD_MAX_CORREO:
        raise ErrorAutenticacion("Ingresa un correo electrónico válido.")
    try:
        validate_email(correo_limpio)
    except ValidationError as exc:
        raise ErrorAutenticacion("Ingresa un correo electrónico válido.") from exc
    if not password or len(password) < 4:
        raise ErrorAutenticacion("La contraseña debe tener al menos 4 caracteres.")
    modelo = get_user_model()
    if modelo.objects.filter(correo=correo_limpio).exists():
        raise CorreoYaRegistrado("Ya existe un usuario registrado con ese correo.")
    usuario = modelo.objects.create_user(
        correo=correo_limpio,
        nombre=nombre_limpio,
        password=password,
        is_staff=bool(es_admin),
        is_superuser=bool(es_admin),
    )
    return _serializar_usuario_publico(usuario)


def actualizar_usuario_desde_admin(
    actor,
    usuario_id,
    *,
    alternar_admin: bool = False,
    alternar_activo: bool = False,
) -> dict:
    modelo = get_user_model()
    objetivo = modelo.objects.filter(pk=usuario_id).first()
    if not objetivo:
        raise ErrorAutenticacion("El usuario no existe.")
    if str(actor.pk) == str(objetivo.pk):
        raise ErrorAutenticacion("No puedes cambiar tu propio rol ni desactivar tu cuenta activa.")
    campos: list[str] = []
    if alternar_admin:
        nuevo_admin = not bool(objetivo.is_staff or objetivo.is_superuser)
        objetivo.is_staff = nuevo_admin
        objetivo.is_superuser = nuevo_admin
        campos.extend(["is_staff", "is_superuser"])
    if alternar_activo:
        objetivo.is_active = not bool(objetivo.is_active)
        campos.append("is_active")
    if campos:
        objetivo.save(update_fields=campos)
    return _serializar_usuario_publico(objetivo)


def buscar_correo_exacto(termino: str):
    correo = normalizar_correo(termino)
    if not correo:
        return None
    return get_user_model().objects.filter(correo=correo, is_active=True).first()
