"""Servicios para enlaces compartidos (vista pública solo lectura, unión y QR)."""
from __future__ import annotations

from datetime import timedelta

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from diagramador.colaboracion import api as colab_api
from diagramador.colaboracion.domain.errores import (
    EnlaceCompartidoInvalido,
    PermisoColaboracionDenegado,
)
from diagramador.colaboracion.domain.reglas import (
    puede_gestionar_equipo,
    validar_dias_expiracion,
    validar_enlace_disponible,
    validar_rol_colaborador,
    validar_tipo_enlace,
)
from diagramador.colaboracion.infrastructure.models import (
    ColaboradorDiagrama,
    EnlaceCompartido,
)
from diagramador.colaboracion.infrastructure.qr import generar_qr_svg
from diagramador.diagramas import api as diagramas_api


def _exigir_propietario(usuario, diagrama_id) -> dict:
    resumen = diagramas_api.obtener_diagrama_resumen(diagrama_id)
    if not resumen:
        raise EnlaceCompartidoInvalido("El diagrama solicitado no existe.")
    if not puede_gestionar_equipo(colab_api.rol_de(usuario.id, diagrama_id)):
        raise PermisoColaboracionDenegado("Solo el propietario puede administrar enlaces compartidos.")
    return resumen


def listar_enlaces_diagrama(usuario, diagrama_id, base_url: str = "") -> dict:
    resumen = _exigir_propietario(usuario, diagrama_id)
    ahora = timezone.now()
    enlaces = []
    for enlace in EnlaceCompartido.objects.filter(diagrama_id=diagrama_id).order_by("-fecha_creacion"):
        ruta = (
            f"/colaboracion/compartido/{enlace.token}/"
            if enlace.tipo == EnlaceCompartido.TIPO_SOLO_LECTURA
            else f"/colaboracion/unirse/{enlace.token}/"
        )
        url_completa = f"{base_url.rstrip('/')}{ruta}" if base_url else ruta
        expirado = enlace.expira_en is not None and ahora >= enlace.expira_en
        agotado = enlace.max_usos is not None and enlace.usos_actuales >= enlace.max_usos
        vigente = enlace.activo and not expirado and not agotado
        enlaces.append(
            {
                "enlace": enlace,
                "url": url_completa,
                "vigente": vigente,
                "expirado": expirado,
                "agotado": agotado,
                "qr_svg": generar_qr_svg(url_completa, escala=3) if vigente else "",
            }
        )
    return {"diagrama": resumen, "enlaces": enlaces}


@transaction.atomic
def crear_enlace(
    usuario,
    diagrama_id,
    *,
    etiqueta: str = "",
    tipo: str = "solo_lectura",
    rol_otorgado: str = "lector",
    dias_vigencia: int = 14,
    max_usos: int | None = None,
) -> EnlaceCompartido:
    _exigir_propietario(usuario, diagrama_id)
    tipo_val = validar_tipo_enlace(tipo)
    rol_val = validar_rol_colaborador(rol_otorgado) if tipo_val == EnlaceCompartido.TIPO_UNIRSE else "lector"
    dias = validar_dias_expiracion(dias_vigencia)

    enlace = EnlaceCompartido.objects.create(
        diagrama_id=diagrama_id,
        creado_por_id=usuario.id,
        etiqueta=(etiqueta or "").strip(),
        tipo=tipo_val,
        rol_otorgado=rol_val,
        expira_en=timezone.now() + timedelta(days=dias),
        max_usos=max_usos if max_usos and max_usos > 0 else None,
    )

    colab_api.evento_colaboracion.send(
        sender=EnlaceCompartido,
        diagrama_id=str(diagrama_id),
        usuario_id=str(usuario.id),
        accion="CREAR_ENLACE_COMPARTIDO",
        resumen=f"Creó enlace compartido ({tipo_val}) vigente por {dias} días",
        metadatos={"tipo": tipo_val, "rol": rol_val, "dias": dias},
    )
    return enlace


@transaction.atomic
def revocar_enlace(usuario, diagrama_id, enlace_id) -> None:
    _exigir_propietario(usuario, diagrama_id)
    enlace = EnlaceCompartido.objects.filter(pk=enlace_id, diagrama_id=diagrama_id).first()
    if not enlace:
        raise EnlaceCompartidoInvalido("El enlace indicado no existe.")
    enlace.activo = False
    enlace.save(update_fields=["activo"])

    colab_api.evento_colaboracion.send(
        sender=EnlaceCompartido,
        diagrama_id=str(diagrama_id),
        usuario_id=str(usuario.id),
        accion="REVOCAR_ENLACE_COMPARTIDO",
        resumen="Revocó un enlace compartido",
        metadatos={"enlace_id": str(enlace.id)},
    )


def obtener_vista_publica(token: str) -> dict:
    enlace = EnlaceCompartido.objects.filter(
        token=token, tipo=EnlaceCompartido.TIPO_SOLO_LECTURA
    ).first()
    if not enlace:
        raise EnlaceCompartidoInvalido("El enlace compartido no existe o no es de vista pública.")
    validar_enlace_disponible(
        activo=enlace.activo,
        expira_en=enlace.expira_en,
        usos_actuales=enlace.usos_actuales,
        max_usos=enlace.max_usos,
        ahora=timezone.now(),
    )
    resumen = diagramas_api.obtener_diagrama_resumen(enlace.diagrama_id)
    if not resumen:
        raise EnlaceCompartidoInvalido("El diagrama asociado ya no está disponible.")

    EnlaceCompartido.objects.filter(pk=enlace.pk).update(usos_actuales=F("usos_actuales") + 1)
    modelo = diagramas_api.obtener_modelo(enlace.diagrama_id)
    validacion = diagramas_api.validar_modelo_actual(enlace.diagrama_id)
    svg = diagramas_api.obtener_svg_diagrama(enlace.diagrama_id)
    return {
        "enlace": enlace,
        "diagrama": resumen,
        "modelo": modelo,
        "validacion": validacion,
        "svg": svg,
    }


def inspeccionar_enlace_union(token: str) -> dict:
    enlace = EnlaceCompartido.objects.filter(
        token=token, tipo=EnlaceCompartido.TIPO_UNIRSE
    ).first()
    if not enlace:
        raise EnlaceCompartidoInvalido("El enlace de unión no existe.")
    validar_enlace_disponible(
        activo=enlace.activo,
        expira_en=enlace.expira_en,
        usos_actuales=enlace.usos_actuales,
        max_usos=enlace.max_usos,
        ahora=timezone.now(),
    )
    resumen = diagramas_api.obtener_diagrama_resumen(enlace.diagrama_id)
    if not resumen:
        raise EnlaceCompartidoInvalido("El diagrama asociado ya no está disponible.")
    return {"enlace": enlace, "diagrama": resumen}


@transaction.atomic
def consumir_enlace_union(usuario, token: str) -> dict:
    datos = inspeccionar_enlace_union(token)
    enlace: EnlaceCompartido = datos["enlace"]
    diagrama = datos["diagrama"]

    if str(diagrama["propietario_id"]) != str(usuario.id):
        ColaboradorDiagrama.objects.update_or_create(
            diagrama_id=enlace.diagrama_id,
            usuario_id=usuario.id,
            defaults={
                "rol": enlace.rol_otorgado,
                "agregado_por_id": enlace.creado_por_id,
            },
        )
        EnlaceCompartido.objects.filter(pk=enlace.pk).update(usos_actuales=F("usos_actuales") + 1)
        colab_api.evento_colaboracion.send(
            sender=EnlaceCompartido,
            diagrama_id=str(enlace.diagrama_id),
            usuario_id=str(usuario.id),
            accion="UNIRSE_POR_ENLACE",
            resumen=f"Se unió mediante enlace compartido como {enlace.rol_otorgado}",
            metadatos={"rol": enlace.rol_otorgado, "enlace_id": str(enlace.id)},
        )
    return diagrama
