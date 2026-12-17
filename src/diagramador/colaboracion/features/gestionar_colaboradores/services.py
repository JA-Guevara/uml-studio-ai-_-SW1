"""Servicios para gestionar el equipo y las invitaciones de un diagrama."""
from __future__ import annotations

from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from diagramador.autenticacion import api as auth_api
from diagramador.colaboracion import api as colab_api
from diagramador.colaboracion.domain.errores import (
    ColaboradorInvalido,
    PermisoColaboracionDenegado,
)
from diagramador.colaboracion.domain.reglas import (
    DIAS_EXPIRACION_INVITACION_DEFECTO,
    normalizar_correo,
    puede_gestionar_equipo,
    validar_rol_colaborador,
)
from diagramador.colaboracion.infrastructure.models import (
    ColaboradorDiagrama,
    InvitacionColaboracion,
    Notificacion,
)
from diagramador.colaboracion.infrastructure.web_push import enviar_push_usuario
from diagramador.diagramas import api as diagramas_api


def _exigir_propietario(usuario, diagrama_id) -> dict:
    resumen = diagramas_api.obtener_diagrama_resumen(diagrama_id)
    if not resumen:
        raise ColaboradorInvalido("El diagrama solicitado no existe.")
    rol = colab_api.rol_de(usuario.id, diagrama_id)
    if not puede_gestionar_equipo(rol):
        raise PermisoColaboracionDenegado("Solo el propietario puede gestionar colaboradores.")
    return resumen


def obtener_panel_colaboradores(usuario, diagrama_id) -> dict:
    resumen = diagramas_api.obtener_diagrama_resumen(diagrama_id)
    if not resumen:
        raise ColaboradorInvalido("El diagrama solicitado no existe.")
    rol = colab_api.rol_de(usuario.id, diagrama_id)
    if rol is None:
        raise PermisoColaboracionDenegado("No tienes acceso a este diagrama.")

    propietario_id = str(resumen["propietario_id"])
    propietario = auth_api.listar_datos_publicos([propietario_id]).get(propietario_id) or {
        "id": resumen["propietario_id"],
        "nombre": "Propietario",
        "correo": "",
    }

    colabs = list(ColaboradorDiagrama.objects.filter(diagrama_id=diagrama_id).order_by("fecha_ingreso"))
    ids_usuarios = [str(c.usuario_id) for c in colabs]
    mapa_usuarios = auth_api.listar_datos_publicos(ids_usuarios)
    miembros = [
        {
            "id": str(c.id),
            "usuario_id": str(c.usuario_id),
            "rol": c.rol,
            "fecha_ingreso": c.fecha_ingreso,
            "usuario": mapa_usuarios.get(
                str(c.usuario_id),
                {"id": str(c.usuario_id), "nombre": "Colaborador", "correo": ""},
            ),
        }
        for c in colabs
    ]

    ahora = timezone.now()
    invitaciones = list(
        InvitacionColaboracion.objects.filter(
            diagrama_id=diagrama_id,
            estado=InvitacionColaboracion.ESTADO_PENDIENTE,
            expira_en__gt=ahora,
        ).order_by("-fecha_creacion")
    )

    return {
        "diagrama": resumen,
        "rol_actual": rol,
        "es_propietario": puede_gestionar_equipo(rol),
        "propietario": propietario,
        "miembros": miembros,
        "invitaciones": invitaciones,
    }


@transaction.atomic
def invitar_por_correo(
    usuario,
    diagrama_id,
    *,
    correo: str,
    rol: str,
    mensaje: str = "",
) -> InvitacionColaboracion:
    resumen = _exigir_propietario(usuario, diagrama_id)
    correo_limpio = normalizar_correo(correo)
    rol_valido = validar_rol_colaborador(rol)

    if correo_limpio == usuario.correo.lower():
        raise ColaboradorInvalido("Ya eres el propietario de este diagrama.")

    destino = auth_api.buscar_por_correo(correo_limpio)
    if destino and ColaboradorDiagrama.objects.filter(
        diagrama_id=diagrama_id, usuario_id=destino.id
    ).exists():
        raise ColaboradorInvalido("Este usuario ya es colaborador del diagrama.")

    # Si había una invitación pendiente previa para el mismo correo, se renueva
    ahora = timezone.now()
    InvitacionColaboracion.objects.filter(
        diagrama_id=diagrama_id,
        correo_destino__iexact=correo_limpio,
        estado=InvitacionColaboracion.ESTADO_PENDIENTE,
    ).update(estado=InvitacionColaboracion.ESTADO_REVOCADA)

    invitacion = InvitacionColaboracion.objects.create(
        diagrama_id=diagrama_id,
        invitado_por_id=usuario.id,
        usuario_invitado_id=destino.id if destino else None,
        correo_destino=correo_limpio,
        rol=rol_valido,
        mensaje=(mensaje or "").strip(),
        expira_en=ahora + timedelta(days=DIAS_EXPIRACION_INVITACION_DEFECTO),
    )

    if destino:
        nombre_rem = getattr(usuario, "nombre", "") or usuario.correo
        titulo = f"{nombre_rem} te invitó a «{resumen['titulo']}»"
        cuerpo = (
            f"Rol asignado: {rol_valido.title()}."
            + (f" Nota: {invitacion.mensaje}" if invitacion.mensaje else "")
        )
        Notificacion.objects.create(
            usuario_id=destino.id,
            diagrama_id=diagrama_id,
            tipo=Notificacion.TIPO_INVITACION,
            titulo=titulo[:160],
            cuerpo=cuerpo,
            enlace="/colaboracion/invitaciones/",
        )
        enviar_push_usuario(destino.id, titulo, cuerpo, "/colaboracion/invitaciones/")

    colab_api.evento_colaboracion.send(
        sender=InvitacionColaboracion,
        diagrama_id=str(diagrama_id),
        usuario_id=str(usuario.id),
        accion="INVITAR_COLABORADOR",
        resumen=f"Invitó a {correo_limpio} como {rol_valido}",
        metadatos={"correo": correo_limpio, "rol": rol_valido},
    )
    return invitacion


@transaction.atomic
def cambiar_rol_colaborador(usuario, diagrama_id, colaborador_id, nuevo_rol: str) -> ColaboradorDiagrama:
    resumen = _exigir_propietario(usuario, diagrama_id)
    rol_valido = validar_rol_colaborador(nuevo_rol)
    colab = ColaboradorDiagrama.objects.filter(pk=colaborador_id, diagrama_id=diagrama_id).first()
    if not colab:
        raise ColaboradorInvalido("El colaborador no existe en este diagrama.")
    colab.rol = rol_valido
    colab.save(update_fields=["rol"])

    nombre_rem = getattr(usuario, "nombre", "") or usuario.correo
    Notificacion.objects.create(
        usuario_id=colab.usuario_id,
        diagrama_id=diagrama_id,
        tipo=Notificacion.TIPO_ROL,
        titulo=f"Tu rol en «{resumen['titulo']}» ahora es {rol_valido.title()}",
        cuerpo=f"{nombre_rem} actualizó tus permisos de colaboración.",
        enlace=f"/diagramas/{resumen['slug']}/",
    )

    colab_api.evento_colaboracion.send(
        sender=ColaboradorDiagrama,
        diagrama_id=str(diagrama_id),
        usuario_id=str(usuario.id),
        accion="CAMBIAR_ROL_COLABORADOR",
        resumen=f"Cambió rol de colaborador a {rol_valido}",
        metadatos={"colaborador_usuario_id": str(colab.usuario_id), "rol": rol_valido},
    )
    return colab


@transaction.atomic
def retirar_colaborador(usuario, diagrama_id, colaborador_id) -> None:
    _exigir_propietario(usuario, diagrama_id)
    colab = ColaboradorDiagrama.objects.filter(pk=colaborador_id, diagrama_id=diagrama_id).first()
    if not colab:
        raise ColaboradorInvalido("El colaborador no existe en este diagrama.")
    uid_retirado = str(colab.usuario_id)
    colab.delete()

    colab_api.evento_colaboracion.send(
        sender=ColaboradorDiagrama,
        diagrama_id=str(diagrama_id),
        usuario_id=str(usuario.id),
        accion="RETIRAR_COLABORADOR",
        resumen="Retiró a un colaborador del diagrama",
        metadatos={"colaborador_usuario_id": uid_retirado},
    )


@transaction.atomic
def revocar_invitacion(usuario, diagrama_id, invitacion_id) -> None:
    _exigir_propietario(usuario, diagrama_id)
    inv = InvitacionColaboracion.objects.filter(
        pk=invitacion_id,
        diagrama_id=diagrama_id,
        estado=InvitacionColaboracion.ESTADO_PENDIENTE,
    ).first()
    if not inv:
        raise ColaboradorInvalido("La invitación pendiente no existe.")
    inv.estado = InvitacionColaboracion.ESTADO_REVOCADA
    inv.fecha_respuesta = timezone.now()
    inv.save(update_fields=["estado", "fecha_respuesta"])

    colab_api.evento_colaboracion.send(
        sender=InvitacionColaboracion,
        diagrama_id=str(diagrama_id),
        usuario_id=str(usuario.id),
        accion="REVOCAR_INVITACION",
        resumen=f"Revocó la invitación para {inv.correo_destino}",
        metadatos={"correo": inv.correo_destino},
    )
