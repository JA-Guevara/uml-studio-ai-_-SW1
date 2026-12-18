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
from diagramador.colaboracion.infrastructure.correo import enviar_correo_invitacion, smtp_configurado
from diagramador.colaboracion.infrastructure.models import (
    ColaboradorDiagrama,
    InvitacionColaboracion,
    Notificacion,
)
from diagramador.colaboracion.infrastructure.notificaciones_ws import emitir_notificacion_ws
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


def obtener_panel_colaboradores(usuario, diagrama_id, *, base_url: str = "") -> dict:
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
    prefijo = (base_url or "").rstrip("/")
    for inv in invitaciones:
        inv.url_invitacion = f"{prefijo}/colaboracion/invitaciones/token/{inv.token}/"
        inv.usuario_registrado = bool(inv.usuario_invitado_id or auth_api.buscar_por_correo(inv.correo_destino))

    return {
        "diagrama": resumen,
        "rol_actual": rol,
        "es_propietario": puede_gestionar_equipo(rol),
        "propietario": propietario,
        "miembros": miembros,
        "invitaciones": invitaciones,
        "smtp_activo": smtp_configurado(),
    }


@transaction.atomic
def invitar_por_correo(
    usuario,
    diagrama_id,
    *,
    correo: str,
    rol: str,
    mensaje: str = "",
    base_url: str = "",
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

    nombre_rem = getattr(usuario, "nombre", "") or usuario.correo
    ruta_token = f"/colaboracion/invitaciones/token/{invitacion.token}/"
    prefijo = (base_url or "").rstrip("/")
    url_invitacion = f"{prefijo}{ruta_token}" if prefijo else ruta_token

    if destino:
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
            enlace=ruta_token,
        )
        emitir_notificacion_ws(
            destino.id,
            titulo=titulo,
            cuerpo=cuerpo,
            enlace=ruta_token,
            tipo=Notificacion.TIPO_INVITACION,
        )
        enviar_push_usuario(destino.id, titulo, cuerpo, ruta_token)

    correo_enviado, motivo_correo = enviar_correo_invitacion(
        correo_destino=correo_limpio,
        titulo_diagrama=resumen["titulo"],
        nombre_remitente=nombre_rem,
        rol=rol_valido,
        mensaje=invitacion.mensaje,
        url_invitacion=url_invitacion,
    )
    invitacion.usuario_registrado = bool(destino)
    invitacion.nombre_destino = getattr(destino, "nombre", "") if destino else ""
    invitacion.correo_enviado = correo_enviado
    invitacion.motivo_correo = motivo_correo
    invitacion.url_invitacion = url_invitacion

    colab_api.evento_colaboracion.send(
        sender=InvitacionColaboracion,
        diagrama_id=str(diagrama_id),
        usuario_id=str(usuario.id),
        accion="INVITAR_COLABORADOR",
        resumen=f"Invitó a {correo_limpio} como {rol_valido}",
        metadatos={"correo": correo_limpio, "rol": rol_valido, "correo_enviado": correo_enviado},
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
    titulo_rol = f"Tu rol en «{resumen['titulo']}» ahora es {rol_valido.title()}"
    cuerpo_rol = f"{nombre_rem} actualizó tus permisos de colaboración."
    enlace_rol = f"/diagramas/{resumen['slug']}/"
    Notificacion.objects.create(
        usuario_id=colab.usuario_id,
        diagrama_id=diagrama_id,
        tipo=Notificacion.TIPO_ROL,
        titulo=titulo_rol,
        cuerpo=cuerpo_rol,
        enlace=enlace_rol,
    )
    emitir_notificacion_ws(
        colab.usuario_id,
        titulo=titulo_rol,
        cuerpo=cuerpo_rol,
        enlace=enlace_rol,
        tipo=Notificacion.TIPO_ROL,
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
    resumen = _exigir_propietario(usuario, diagrama_id)
    colab = ColaboradorDiagrama.objects.filter(pk=colaborador_id, diagrama_id=diagrama_id).first()
    if not colab:
        raise ColaboradorInvalido("El colaborador no existe en este diagrama.")
    uid_retirado = str(colab.usuario_id)
    colab.delete()

    nombre_rem = getattr(usuario, "nombre", "") or usuario.correo
    titulo_ret = f"Acceso retirado de «{resumen['titulo']}»"
    cuerpo_ret = f"{nombre_rem} te retiró del equipo de este proyecto."
    Notificacion.objects.create(
        usuario_id=uid_retirado,
        diagrama_id=diagrama_id,
        tipo=Notificacion.TIPO_ROL,
        titulo=titulo_ret,
        cuerpo=cuerpo_ret,
        enlace="/diagramas/",
    )
    emitir_notificacion_ws(
        uid_retirado,
        titulo=titulo_ret,
        cuerpo=cuerpo_ret,
        enlace="/diagramas/",
        tipo=Notificacion.TIPO_ROL,
    )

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
