"""API pública de colaboracion (PAQ-03): ÚNICA puerta para otras apps.

Provee verificación de roles/permisos, lista de diagramas compartidos,
consulta de bloqueos activos y señal pública `evento_colaboracion` para bitacora.
"""
from __future__ import annotations


from django.db import transaction
from django.db.models import Q
from django.dispatch import Signal
from django.utils import timezone

from diagramador.colaboracion.domain.errores import (
    ColaboradorInvalido,
    EnlaceCompartidoInvalido,
    InvitacionInvalida,
    PermisoColaboracionDenegado,
)
from diagramador.colaboracion.domain.reglas import (
    MATRIZ_PERMISOS_ROLES,
    puede_editar_con_rol,
    puede_gestionar_equipo,
    puede_ver_con_rol,
)
from diagramador.colaboracion.infrastructure import bloqueos as gestor_bloqueos
from diagramador.colaboracion.infrastructure.models import (
    ColaboradorDiagrama,
    InvitacionColaboracion,
    Notificacion,
)
from diagramador.diagramas import api as diagramas_api

# Señal pública escuchada por bitacora (PAQ-07) sin acoplar colaboracion -> bitacora
evento_colaboracion = Signal()


def rol_de(usuario_id, diagrama_id) -> str | None:
    """Devuelve 'propietario', 'editor', 'lector' o None si no tiene acceso."""
    if not usuario_id or not diagrama_id:
        return None
    propietario_id = diagramas_api.obtener_propietario_id(diagrama_id)
    if not propietario_id:
        return None
    if str(propietario_id) == str(usuario_id):
        return "propietario"
    rol = (
        ColaboradorDiagrama.objects.filter(diagrama_id=diagrama_id, usuario_id=usuario_id)
        .values_list("rol", flat=True)
        .first()
    )
    return rol


def puede_ver(usuario_id, diagrama_id) -> bool:
    return puede_ver_con_rol(rol_de(usuario_id, diagrama_id))


def puede_editar(usuario_id, diagrama_id) -> bool:
    return puede_editar_con_rol(rol_de(usuario_id, diagrama_id))


def listar_diagramas_compartidos(usuario_id) -> list[str]:
    if not usuario_id:
        return []
    return [
        str(did)
        for did in ColaboradorDiagrama.objects.filter(usuario_id=usuario_id).values_list(
            "diagrama_id", flat=True
        )
    ]


def listar_miembros_diagrama(diagrama_id) -> list[dict]:
    """Devuelve propietario + colaboradores con su rol para consultas de IA/equipo."""
    resumen = diagramas_api.obtener_diagrama_resumen(diagrama_id)
    if not resumen:
        return []
    miembros = [{"usuario_id": resumen["propietario_id"], "rol": "propietario"}]
    for colab in ColaboradorDiagrama.objects.filter(diagrama_id=diagrama_id):
        miembros.append({"usuario_id": str(colab.usuario_id), "rol": colab.rol})
    return miembros


def obtener_bloqueo_elemento(diagrama_id, elemento_id: str) -> dict | None:
    return gestor_bloqueos.obtener_bloqueo(diagrama_id, elemento_id)


def listar_bloqueos_diagrama(diagrama_id) -> dict[str, dict]:
    return gestor_bloqueos.listar_bloqueos(diagrama_id)


def contar_invitaciones_pendientes(usuario) -> int:
    if not usuario or not getattr(usuario, "is_authenticated", False):
        return 0
    ahora = timezone.now()
    return InvitacionColaboracion.objects.filter(
        Q(usuario_invitado_id=usuario.id) | Q(correo_destino__iexact=usuario.correo),
        estado=InvitacionColaboracion.ESTADO_PENDIENTE,
        expira_en__gt=ahora,
    ).count()


def contar_notificaciones_no_leidas(usuario) -> int:
    if not usuario or not getattr(usuario, "is_authenticated", False):
        return 0
    return Notificacion.objects.filter(usuario_id=usuario.id, leida=False).count()


def obtener_matriz_permisos() -> list[dict]:
    """Devuelve la matriz oficial de permisos por rol (Propietario, Editor, Lector)."""
    return [dict(item) for item in MATRIZ_PERMISOS_ROLES]


@transaction.atomic
def enviar_invitaciones_iniciales(
    usuario,
    diagrama_id,
    invitados: list[dict],
) -> tuple[int, list[str]]:
    """Invita a los integrantes al crear un proyecto. Delega en el caso de uso invitar_por_correo."""
    from diagramador.colaboracion.features.gestionar_colaboradores.services import invitar_por_correo

    resumen = diagramas_api.obtener_diagrama_resumen(diagrama_id)
    if not resumen or not puede_gestionar_equipo(rol_de(usuario.id, diagrama_id)):
        return 0, ["Solo el propietario puede invitar integrantes."]

    enviadas = 0
    avisos: list[str] = []
    vistos: set[str] = set()
    for item in invitados or []:
        correo = str(item.get("correo") or "").strip().lower()
        if not correo or correo in vistos:
            continue
        vistos.add(correo)
        try:
            invitar_por_correo(
                usuario,
                diagrama_id,
                correo=correo,
                rol=str(item.get("rol") or "editor").strip().lower(),
                mensaje=str(item.get("mensaje") or "Invitación inicial al crear el proyecto.")[:280],
            )
            enviadas += 1
        except (ColaboradorInvalido, PermisoColaboracionDenegado) as exc:
            avisos.append(f"{correo}: {exc}")
    return enviadas, avisos


def crear_enlace_inicial(
    usuario,
    diagrama_id,
    *,
    tipo: str = "solo_lectura",
    rol_otorgado: str = "lector",
    dias_vigencia: int = 14,
    etiqueta: str = "Enlace inicial del proyecto",
) -> str | None:
    """Crea el enlace compartido inicial de un proyecto. Delega en el caso de uso crear_enlace."""
    from diagramador.colaboracion.features.compartir_enlace.services import crear_enlace

    try:
        enlace = crear_enlace(
            usuario,
            diagrama_id,
            etiqueta=etiqueta,
            tipo=tipo,
            rol_otorgado=rol_otorgado,
            dias_vigencia=dias_vigencia,
        )
    except (ColaboradorInvalido, EnlaceCompartidoInvalido, PermisoColaboracionDenegado):
        return None
    return enlace.token


def listar_bandeja_usuario(usuario) -> dict:
    """Devuelve notificaciones e invitaciones pendientes serializadas para clientes externos."""
    from diagramador.colaboracion.features.responder_invitaciones.services import listar_bandeja

    bandeja = listar_bandeja(usuario)
    notificaciones = [
        {
            "id": str(n.id),
            "diagrama_id": str(n.diagrama_id) if n.diagrama_id else None,
            "tipo": n.tipo,
            "titulo": n.titulo,
            "cuerpo": n.cuerpo,
            "enlace": n.enlace,
            "leida": bool(n.leida),
            "fecha_creacion": n.fecha_creacion.isoformat(),
        }
        for n in bandeja["notificaciones"]
    ]
    invitaciones = [
        {
            "id": str(item["invitacion"].id),
            "diagrama_id": str(item["diagrama"]["id"]),
            "diagrama_titulo": item["diagrama"]["titulo"],
            "rol": item["invitacion"].rol,
            "mensaje": item["invitacion"].mensaje,
            "remitente_nombre": item["remitente"].get("nombre", "Usuario"),
            "expira_en": item["invitacion"].expira_en.isoformat(),
            "fecha_creacion": item["invitacion"].fecha_creacion.isoformat(),
        }
        for item in bandeja["invitaciones"]
    ]
    return {
        "notificaciones": notificaciones,
        "invitaciones": invitaciones,
        "no_leidas": bandeja["no_leidas"],
    }


def marcar_notificacion_leida(usuario, notificacion_id) -> bool:
    """Marca como leída una notificación propia del usuario."""
    actualizadas = Notificacion.objects.filter(pk=notificacion_id, usuario_id=usuario.id).update(leida=True)
    return actualizadas > 0


def responder_invitacion(usuario, invitacion_id, *, aceptar: bool) -> dict | None:
    """Acepta o rechaza una invitación pendiente delegando en responder_invitaciones."""
    from diagramador.colaboracion.features.responder_invitaciones.services import (
        aceptar_invitacion,
        rechazar_invitacion,
    )

    if aceptar:
        return aceptar_invitacion(usuario, invitacion_id)
    rechazar_invitacion(usuario, invitacion_id)
    return None


__all__ = [
    "ColaboradorInvalido",
    "EnlaceCompartidoInvalido",
    "InvitacionInvalida",
    "PermisoColaboracionDenegado",
    "contar_invitaciones_pendientes",
    "contar_notificaciones_no_leidas",
    "crear_enlace_inicial",
    "enviar_invitaciones_iniciales",
    "evento_colaboracion",
    "listar_bandeja_usuario",
    "listar_bloqueos_diagrama",
    "listar_diagramas_compartidos",
    "listar_miembros_diagrama",
    "marcar_notificacion_leida",
    "obtener_bloqueo_elemento",
    "obtener_matriz_permisos",
    "puede_editar",
    "puede_ver",
    "responder_invitacion",
    "rol_de",
]
