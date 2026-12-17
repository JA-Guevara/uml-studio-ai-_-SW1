"""API pública de colaboracion (PAQ-03): ÚNICA puerta para otras apps.

Provee verificación de roles/permisos, lista de diagramas compartidos,
consulta de bloqueos activos y señal pública `evento_colaboracion` para bitacora.
"""
from __future__ import annotations

from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.dispatch import Signal
from django.utils import timezone

from diagramador.autenticacion import api as auth_api
from diagramador.colaboracion.domain.errores import (
    ColaboradorInvalido,
    EnlaceCompartidoInvalido,
    PermisoColaboracionDenegado,
)
from diagramador.colaboracion.domain.reglas import (
    DIAS_EXPIRACION_INVITACION_DEFECTO,
    MATRIZ_PERMISOS_ROLES,
    normalizar_correo,
    puede_editar_con_rol,
    puede_gestionar_equipo,
    puede_ver_con_rol,
    validar_dias_expiracion,
    validar_rol_colaborador,
    validar_tipo_enlace,
)
from diagramador.colaboracion.infrastructure import bloqueos as gestor_bloqueos
from diagramador.colaboracion.infrastructure.models import (
    ColaboradorDiagrama,
    EnlaceCompartido,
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
    """Envía invitaciones iniciales al crear un proyecto sin acoplar api -> features."""
    resumen = diagramas_api.obtener_diagrama_resumen(diagrama_id)
    if not resumen or not puede_gestionar_equipo(rol_de(usuario.id, diagrama_id)):
        return 0, ["Solo el propietario puede invitar integrantes."]

    enviadas = 0
    avisos: list[str] = []
    vistos: set[str] = set()
    ahora = timezone.now()
    nombre_remitente = getattr(usuario, "nombre", "") or usuario.correo

    for item in invitados or []:
        correo_raw = str(item.get("correo") or "").strip().lower()
        rol_raw = str(item.get("rol") or "editor").strip().lower()
        if not correo_raw or correo_raw in vistos:
            continue
        vistos.add(correo_raw)
        try:
            correo_limpio = normalizar_correo(correo_raw)
            rol_valido = validar_rol_colaborador(rol_raw)
            if correo_limpio == usuario.correo.lower():
                raise ColaboradorInvalido("Ya eres el propietario de este proyecto.")
            destino = auth_api.buscar_por_correo(correo_limpio)
            if destino and ColaboradorDiagrama.objects.filter(
                diagrama_id=diagrama_id, usuario_id=destino.id
            ).exists():
                raise ColaboradorInvalido("Este usuario ya es colaborador del proyecto.")

            InvitacionColaboracion.objects.filter(
                diagrama_id=diagrama_id,
                correo_destino__iexact=correo_limpio,
                estado=InvitacionColaboracion.ESTADO_PENDIENTE,
            ).update(estado=InvitacionColaboracion.ESTADO_REVOCADA)

            inv = InvitacionColaboracion.objects.create(
                diagrama_id=diagrama_id,
                invitado_por_id=usuario.id,
                usuario_invitado_id=destino.id if destino else None,
                correo_destino=correo_limpio,
                rol=rol_valido,
                mensaje=str(item.get("mensaje") or "Invitación inicial al crear el proyecto.")[:280],
                expira_en=ahora + timedelta(days=DIAS_EXPIRACION_INVITACION_DEFECTO),
            )
            if destino:
                Notificacion.objects.create(
                    usuario_id=destino.id,
                    diagrama_id=diagrama_id,
                    tipo=Notificacion.TIPO_INVITACION,
                    titulo=f"{nombre_remitente} te invitó a «{resumen['titulo']}»",
                    cuerpo=f"Rol propuesto: {rol_valido.title()}.",
                    enlace="/colaboracion/invitaciones/",
                )
            evento_colaboracion.send(
                sender=InvitacionColaboracion,
                diagrama_id=str(diagrama_id),
                usuario_id=str(usuario.id),
                accion="INVITAR_COLABORADOR",
                resumen=f"Invitó a {correo_limpio} como {rol_valido}",
                metadatos={"correo": correo_limpio, "rol": rol_valido, "invitacion_id": str(inv.id)},
            )
            enviadas += 1
        except (ColaboradorInvalido, PermisoColaboracionDenegado) as exc:
            avisos.append(f"{correo_raw}: {exc}")
    return enviadas, avisos


@transaction.atomic
def crear_enlace_inicial(
    usuario,
    diagrama_id,
    *,
    tipo: str = "solo_lectura",
    rol_otorgado: str = "lector",
    dias_vigencia: int = 14,
    etiqueta: str = "Enlace inicial del proyecto",
) -> str | None:
    """Genera un enlace compartido + QR al crear un proyecto sin acoplar api -> features."""
    resumen = diagramas_api.obtener_diagrama_resumen(diagrama_id)
    if not resumen or not puede_gestionar_equipo(rol_de(usuario.id, diagrama_id)):
        return None
    try:
        tipo_val = validar_tipo_enlace(tipo)
        rol_val = validar_rol_colaborador(rol_otorgado) if tipo_val == EnlaceCompartido.TIPO_UNIRSE else "lector"
        dias = validar_dias_expiracion(dias_vigencia)
    except (ColaboradorInvalido, EnlaceCompartidoInvalido):
        return None

    enlace = EnlaceCompartido.objects.create(
        diagrama_id=diagrama_id,
        creado_por_id=usuario.id,
        etiqueta=(etiqueta or "").strip(),
        tipo=tipo_val,
        rol_otorgado=rol_val,
        expira_en=timezone.now() + timedelta(days=dias),
    )
    evento_colaboracion.send(
        sender=EnlaceCompartido,
        diagrama_id=str(diagrama_id),
        usuario_id=str(usuario.id),
        accion="CREAR_ENLACE_COMPARTIDO",
        resumen=f"Creó enlace compartido ({tipo_val}) vigente por {dias} días",
        metadatos={"tipo": tipo_val, "rol": rol_val, "dias": dias},
    )
    return enlace.token
