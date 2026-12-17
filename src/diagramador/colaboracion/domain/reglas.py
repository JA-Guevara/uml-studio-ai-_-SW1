"""Reglas puras de negocio para roles, invitaciones, enlaces compartidos y presencia."""
from __future__ import annotations

import hashlib
from datetime import datetime

from diagramador.colaboracion.domain.contratos import (
    ROLES_COLABORADOR,
    TIPOS_ENLACE,
)
from diagramador.colaboracion.domain.errores import (
    ColaboradorInvalido,
    EnlaceCompartidoInvalido,
    InvitacionInvalida,
)

DIAS_EXPIRACION_INVITACION_DEFECTO = 7
DIAS_EXPIRACION_ENLACE_DEFECTO = 14
MAX_DIAS_EXPIRACION_ENLACE = 365

PALETA_PRESENCIA = (
    "#2563EB",
    "#059669",
    "#D97706",
    "#DC2626",
    "#7C3AED",
    "#0891B2",
    "#DB2777",
    "#4F46E5",
)


def validar_rol_colaborador(rol: str) -> str:
    limpio = (rol or "").strip().lower()
    if limpio not in ROLES_COLABORADOR:
        raise ColaboradorInvalido(f"Rol inválido '{rol}'. Usa 'editor' o 'lector'.")
    return limpio


def validar_tipo_enlace(tipo: str) -> str:
    limpio = (tipo or "solo_lectura").strip().lower()
    if limpio not in TIPOS_ENLACE:
        raise EnlaceCompartidoInvalido(
            f"Tipo de enlace inválido '{tipo}'. Usa 'solo_lectura' o 'unirse_colaboracion'."
        )
    return limpio


def validar_dias_expiracion(dias: int | None) -> int:
    if dias is None:
        return DIAS_EXPIRACION_ENLACE_DEFECTO
    if dias < 1 or dias > MAX_DIAS_EXPIRACION_ENLACE:
        raise EnlaceCompartidoInvalido(
            f"Los días de vigencia deben estar entre 1 y {MAX_DIAS_EXPIRACION_ENLACE}."
        )
    return int(dias)


def normalizar_correo(correo: str) -> str:
    limpio = (correo or "").strip().lower()
    if not limpio or "@" not in limpio or "." not in limpio.split("@")[-1]:
        raise ColaboradorInvalido("Ingresa un correo electrónico válido.")
    return limpio


def validar_invitacion_activa(estado: str, expira_en: datetime, ahora: datetime) -> None:
    if estado != "pendiente":
        raise InvitacionInvalida(f"La invitación ya no está pendiente (estado: {estado}).")
    if ahora >= expira_en:
        raise InvitacionInvalida("La invitación ha expirado.")


def validar_enlace_disponible(
    *,
    activo: bool,
    expira_en: datetime | None,
    usos_actuales: int,
    max_usos: int | None,
    ahora: datetime,
) -> None:
    if not activo:
        raise EnlaceCompartidoInvalido("Este enlace fue revocado por el propietario.")
    if expira_en is not None and ahora >= expira_en:
        raise EnlaceCompartidoInvalido("Este enlace compartido ya expiró.")
    if max_usos is not None and usos_actuales >= max_usos:
        raise EnlaceCompartidoInvalido("Este enlace alcanzó el límite máximo de usos.")


def puede_gestionar_equipo(rol: str | None) -> bool:
    return rol == "propietario"


def puede_editar_con_rol(rol: str | None) -> bool:
    return rol in {"propietario", "editor"}


def puede_ver_con_rol(rol: str | None) -> bool:
    return rol in {"propietario", "editor", "lector"}


def color_para_usuario(usuario_id: str) -> str:
    digest = hashlib.sha256(str(usuario_id).encode("utf-8")).digest()
    return PALETA_PRESENCIA[digest[0] % len(PALETA_PRESENCIA)]


MATRIZ_PERMISOS_ROLES: tuple[dict, ...] = (
    {
        "rol": "propietario",
        "etiqueta": "Propietario",
        "resumen": "Control total del proyecto, equipo, enlaces QR y eliminación.",
        "permisos": {
            "ver_y_exportar": True,
            "modelar_y_ia": True,
            "versiones": True,
            "generar_codigo": True,
            "gestionar_acceso_qr": True,
            "eliminar_proyecto": True,
        },
    },
    {
        "rol": "editor",
        "etiqueta": "Editor",
        "resumen": "Modela UML en tiempo real, usa IA/voz/foto, importa XMI y guarda versiones.",
        "permisos": {
            "ver_y_exportar": True,
            "modelar_y_ia": True,
            "versiones": True,
            "generar_codigo": True,
            "gestionar_acceso_qr": False,
            "eliminar_proyecto": False,
        },
    },
    {
        "rol": "lector",
        "etiqueta": "Lector",
        "resumen": "Consulta el lienzo en vivo, valida QA, revisa bitácora y descarga código/XMI.",
        "permisos": {
            "ver_y_exportar": True,
            "modelar_y_ia": False,
            "versiones": False,
            "generar_codigo": True,
            "gestionar_acceso_qr": False,
            "eliminar_proyecto": False,
        },
    },
)
