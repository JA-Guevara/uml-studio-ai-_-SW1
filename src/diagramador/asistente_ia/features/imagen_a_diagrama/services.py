"""Servicio imagen → diagrama UML (genera propuesta confirmable en el chat IA)."""
from __future__ import annotations

from django.db import transaction

from diagramador.asistente_ia import contenedor
from diagramador.asistente_ia.domain.errores import ImagenInvalida, PermisoIADenegado
from diagramador.asistente_ia.domain.politica_acciones import (
    evaluar_riesgo_acciones,
    filtrar_y_validar_acciones,
)
from diagramador.asistente_ia.infrastructure.models import (
    MensajeAsistente,
    SolicitudAccionIA,
)
from diagramador.colaboracion import api as colaboracion_api
from diagramador.diagramas import api as diagramas_api


def analizar_imagen_uml(
    usuario,
    diagrama_id,
    *,
    imagen_bytes: bytes,
    nombre_archivo: str,
    mime: str,
    canal: str = "grupal",
) -> dict:
    if not colaboracion_api.puede_editar(usuario.id, diagrama_id):
        raise PermisoIADenegado("Solo editores y propietarios pueden importar UML desde imagen.")
    if not imagen_bytes:
        raise ImagenInvalida("La imagen enviada está vacía.")

    canal_norm = (
        MensajeAsistente.CANAL_PRIVADO
        if str(canal or "").strip().lower() == MensajeAsistente.CANAL_PRIVADO
        else MensajeAsistente.CANAL_GRUPAL
    )
    propietario_id = usuario.id if canal_norm == MensajeAsistente.CANAL_PRIVADO else None

    modelo = diagramas_api.obtener_modelo(diagrama_id)
    extractor = contenedor.obtener_extractor_vision()
    resultado = extractor.extraer_desde_imagen(imagen_bytes, mime, modelo)
    if not colaboracion_api.puede_editar(usuario.id, diagrama_id):
        raise PermisoIADenegado("Tu permiso cambió mientras se procesaba la fotografía.")
    modelo = diagramas_api.obtener_modelo(diagrama_id)
    acciones_candidatas, advertencias = filtrar_y_validar_acciones(resultado.acciones, modelo, limite=300)
    acciones_validas = []
    modelo_simulado = modelo
    for accion in acciones_candidatas:
        try:
            modelo_simulado, _ = diagramas_api.previsualizar_operaciones(
                modelo_simulado, [accion.a_operacion_diagrama()]
            )
            acciones_validas.append(accion)
        except diagramas_api.ErrorDiagramas as exc:
            advertencias.append(str(exc))
    if not acciones_validas:
        raise ImagenInvalida(
            "No se pudieron extraer acciones aplicables de la imagen. " + " ".join(advertencias)
        )

    respuesta_texto = resultado.respuesta
    if advertencias:
        respuesta_texto = f"{respuesta_texto} (Omitidas {len(advertencias)} acción(es) repetida(s) o inválida(s).)"

    with transaction.atomic():
        return _persistir_propuesta(usuario, diagrama_id, nombre_archivo, canal_norm, propietario_id, resultado, respuesta_texto, acciones_validas)


def registrar_revision_imagen(usuario, diagrama_id, extraido: dict, clases: int, relaciones: int) -> None:
    """Deja la lectura, la procedencia y las dudas en el chat privado del propietario."""
    resumen = extraido.get("respuesta") or "Lectura de foto UML."
    resumen += f"\n\nElementos aplicados al nuevo lienzo: {clases} clases, {relaciones} relaciones."
    avisos = extraido.get("advertencias") or []
    if avisos:
        resumen += "\nAvisos: " + " ".join(avisos)
    MensajeAsistente.objects.create(diagrama_id=diagrama_id, canal=MensajeAsistente.CANAL_PRIVADO,
        propietario_canal_id=usuario.id, rol=MensajeAsistente.ROL_ASISTENTE, contenido=resumen,
        motor=str(extraido.get("motor", ""))[:60], intencion="vision_uml")


def _persistir_propuesta(usuario, diagrama_id, nombre_archivo, canal_norm, propietario_id, resultado, respuesta_texto, acciones_validas):
    MensajeAsistente.objects.create(
        diagrama_id=diagrama_id,
        usuario_id=usuario.id,
        canal=canal_norm,
        propietario_canal_id=propietario_id,
        rol=MensajeAsistente.ROL_USUARIO,
        contenido=f"📷 Subió imagen UML: {nombre_archivo}",
        intencion="vision_uml",
    )
    msg_ia = MensajeAsistente.objects.create(
        diagrama_id=diagrama_id,
        canal=canal_norm,
        propietario_canal_id=propietario_id,
        rol=MensajeAsistente.ROL_ASISTENTE,
        contenido=respuesta_texto,
        motor=resultado.motor,
        intencion="vision_uml",
    )

    solicitud = None
    if acciones_validas:
        solicitud = SolicitudAccionIA.objects.create(
            diagrama_id=diagrama_id,
            mensaje=msg_ia,
            solicitada_por_id=usuario.id,
            acciones=[a.model_dump() for a in acciones_validas],
            riesgo=evaluar_riesgo_acciones(acciones_validas),
        )

    return {
        "ok": True,
        "canal": canal_norm,
        "motor": resultado.motor,
        "resumen": respuesta_texto,
        "solicitud_id": str(solicitud.id) if solicitud else None,
        "total_acciones": len(acciones_validas),
    }
