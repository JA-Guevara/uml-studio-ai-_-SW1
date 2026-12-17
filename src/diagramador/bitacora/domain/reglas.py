"""Reglas puras de etiquetado, normalización y resumen de eventos de bitácora."""
from __future__ import annotations

from diagramador.bitacora.domain.contratos import ORIGENES_VALIDOS

ETIQUETAS_ACCION: dict[str, str] = {
    "CREAR_DIAGRAMA": "Creó el diagrama",
    "ACTUALIZAR_LIENZO": "Editó el lienzo UML",
    "APLICAR_CAMBIOS_UML": "Aplicó cambios UML",
    "IMPORTAR_MODELO_UML": "Importó modelo XMI/UML",
    "ACTUALIZAR_TEMA_FLUTTER": "Editó estilos Flutter",
    "GUARDAR_VERSION": "Guardó una versión",
    "RESTAURAR_VERSION": "Restauró una versión",
    "INVITAR_COLABORADOR": "Envió una invitación",
    "ACEPTAR_INVITACION": "Aceptó invitación",
    "RECHAZAR_INVITACION": "Rechazó invitación",
    "REVOCAR_INVITACION": "Revocó invitación",
    "CAMBIAR_ROL_COLABORADOR": "Cambió rol",
    "RETIRAR_COLABORADOR": "Retiró colaborador",
    "CREAR_ENLACE_COMPARTIDO": "Creó enlace compartido",
    "REVOCAR_ENLACE_COMPARTIDO": "Revocó enlace compartido",
    "UNIRSE_POR_ENLACE": "Se unió por enlace",
    "GENERAR_CODIGO": "Generó código",
}


def normalizar_origen(origen: str | None) -> str:
    limpio = (origen or "sistema").strip().lower()
    return limpio if limpio in ORIGENES_VALIDOS else "sistema"


def normalizar_accion(accion: str | None) -> str:
    return (accion or "EVENTO").strip().upper()[:80]


def etiqueta_accion(accion: str) -> str:
    clave = normalizar_accion(accion)
    return ETIQUETAS_ACCION.get(clave, clave.replace("_", " ").capitalize())


def resumir_aportes_por_usuario(eventos: list[dict]) -> list[dict]:
    """Agrupa eventos por autor para responder «¿qué hizo cada uno?»."""
    acumulado: dict[str, dict] = {}
    for ev in eventos:
        clave = ev.get("usuario_id") or "sistema"
        nombre = ev.get("autor_nombre") or "Sistema"
        if clave not in acumulado:
            acumulado[clave] = {
                "usuario_id": clave,
                "nombre": nombre,
                "total_cambios": 0,
                "ultimas_acciones": [],
            }
        acumulado[clave]["total_cambios"] += 1
        if len(acumulado[clave]["ultimas_acciones"]) < 4:
            acumulado[clave]["ultimas_acciones"].append(
                f"{ev.get('resumen') or etiqueta_accion(ev.get('accion', ''))} ({ev.get('origen', 'ui')})"
            )
    return sorted(acumulado.values(), key=lambda x: x["total_cambios"], reverse=True)
