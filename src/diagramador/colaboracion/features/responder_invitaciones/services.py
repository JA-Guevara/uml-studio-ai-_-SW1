"""Servicios para responder invitaciones, consultar notificaciones y suscribir Web Push."""
from __future__ import annotations

from django.conf import settings
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from diagramador.autenticacion import api as auth_api
from diagramador.colaboracion import api as colab_api
from diagramador.colaboracion.domain.errores import InvitacionInvalida
from diagramador.colaboracion.domain.reglas import validar_invitacion_activa
from diagramador.colaboracion.infrastructure.models import (
    ColaboradorDiagrama,
    InvitacionColaboracion,
    Notificacion,
    SuscripcionPush,
)
from diagramador.colaboracion.infrastructure.notificaciones_ws import emitir_notificacion_ws
from diagramador.diagramas import api as diagramas_api


def listar_bandeja(usuario) -> dict:
    ahora = timezone.now()
    invitaciones_qs = list(InvitacionColaboracion.objects.filter(
        Q(usuario_invitado_id=usuario.id) | Q(correo_destino__iexact=usuario.correo),
        estado=InvitacionColaboracion.ESTADO_PENDIENTE,
        expira_en__gt=ahora,
    ).order_by("-fecha_creacion"))

    remitentes = auth_api.listar_datos_publicos([inv.invitado_por_id for inv in invitaciones_qs])
    invitaciones = []
    for inv in invitaciones_qs:
        diag = diagramas_api.obtener_diagrama_resumen(inv.diagrama_id)
        remitente = remitentes.get(str(inv.invitado_por_id), {"nombre": "Usuario"})
        if diag:
            invitaciones.append(
                {
                    "invitacion": inv,
                    "diagrama": diag,
                    "remitente": remitente,
                }
            )

    notificaciones = list(Notificacion.objects.filter(usuario_id=usuario.id)[:40])
    no_leidas = sum(1 for n in notificaciones if not n.leida)
    return {
        "invitaciones": invitaciones,
        "notificaciones": notificaciones,
        "no_leidas": no_leidas,
        "vapid_public_key": getattr(settings, "VAPID_PUBLIC_KEY", ""),
    }


def obtener_invitacion_por_token(token: str) -> dict:
    inv = InvitacionColaboracion.objects.filter(token=(token or "").strip()).first()
    if not inv:
        raise InvitacionInvalida("El enlace de invitación no existe o ya no es válido.")
    validar_invitacion_activa(inv.estado, inv.expira_en, timezone.now())
    diagrama = diagramas_api.obtener_diagrama_resumen(inv.diagrama_id)
    if not diagrama:
        raise InvitacionInvalida("El diagrama asociado ya no está disponible.")
    remitente = auth_api.listar_datos_publicos([inv.invitado_por_id]).get(
        str(inv.invitado_por_id), {"nombre": "Usuario"}
    )
    return {
        "invitacion": inv,
        "diagrama": diagrama,
        "remitente": remitente,
    }


def _obtener_invitacion_del_usuario(usuario, invitacion_id) -> InvitacionColaboracion:
    inv = InvitacionColaboracion.objects.filter(
        Q(usuario_invitado_id=usuario.id) | Q(correo_destino__iexact=usuario.correo),
        pk=invitacion_id,
    ).first()
    if not inv:
        raise InvitacionInvalida("La invitación no existe o no corresponde a tu cuenta.")
    validar_invitacion_activa(inv.estado, inv.expira_en, timezone.now())
    return inv


@transaction.atomic
def aceptar_invitacion(usuario, invitacion_id) -> dict:
    inv = _obtener_invitacion_del_usuario(usuario, invitacion_id)
    diagrama = diagramas_api.obtener_diagrama_resumen(inv.diagrama_id)
    if not diagrama:
        raise InvitacionInvalida("El diagrama asociado ya no está disponible.")

    ColaboradorDiagrama.objects.update_or_create(
        diagrama_id=inv.diagrama_id,
        usuario_id=usuario.id,
        defaults={"rol": inv.rol, "agregado_por_id": inv.invitado_por_id},
    )
    inv.usuario_invitado_id = usuario.id
    inv.estado = InvitacionColaboracion.ESTADO_ACEPTADA
    inv.fecha_respuesta = timezone.now()
    inv.save(update_fields=["usuario_invitado_id", "estado", "fecha_respuesta"])

    nombre_usr = getattr(usuario, "nombre", "") or usuario.correo
    titulo_ac = f"{nombre_usr} aceptó colaborar en «{diagrama['titulo']}»"
    cuerpo_ac = f"Se unió con el rol de {inv.rol.title()}."
    enlace_ac = f"/diagramas/{diagrama['slug']}/"
    Notificacion.objects.create(
        usuario_id=inv.invitado_por_id,
        diagrama_id=inv.diagrama_id,
        tipo=Notificacion.TIPO_INVITACION,
        titulo=titulo_ac,
        cuerpo=cuerpo_ac,
        enlace=enlace_ac,
    )
    emitir_notificacion_ws(
        inv.invitado_por_id,
        titulo=titulo_ac,
        cuerpo=cuerpo_ac,
        enlace=enlace_ac,
        tipo=Notificacion.TIPO_INVITACION,
    )

    colab_api.evento_colaboracion.send(
        sender=InvitacionColaboracion,
        diagrama_id=str(inv.diagrama_id),
        usuario_id=str(usuario.id),
        accion="ACEPTAR_INVITACION",
        resumen=f"Aceptó la invitación como {inv.rol}",
        metadatos={"rol": inv.rol},
    )
    return diagrama


@transaction.atomic
def rechazar_invitacion(usuario, invitacion_id) -> None:
    inv = _obtener_invitacion_del_usuario(usuario, invitacion_id)
    inv.usuario_invitado_id = usuario.id
    inv.estado = InvitacionColaboracion.ESTADO_RECHAZADA
    inv.fecha_respuesta = timezone.now()
    inv.save(update_fields=["usuario_invitado_id", "estado", "fecha_respuesta"])

    colab_api.evento_colaboracion.send(
        sender=InvitacionColaboracion,
        diagrama_id=str(inv.diagrama_id),
        usuario_id=str(usuario.id),
        accion="RECHAZAR_INVITACION",
        resumen="Rechazó una invitación de colaboración",
        metadatos={},
    )


def marcar_notificacion_leida(usuario, notificacion_id) -> None:
    Notificacion.objects.filter(pk=notificacion_id, usuario_id=usuario.id).update(leida=True)


def marcar_todas_leidas(usuario) -> int:
    return Notificacion.objects.filter(usuario_id=usuario.id, leida=False).update(leida=True)


def registrar_suscripcion_push(usuario, endpoint: str, p256dh: str, auth: str) -> SuscripcionPush:
    sub, _ = SuscripcionPush.objects.update_or_create(
        endpoint=endpoint,
        defaults={
            "usuario_id": usuario.id,
            "p256dh": p256dh,
            "auth": auth,
            "activa": True,
        },
    )
    return sub
