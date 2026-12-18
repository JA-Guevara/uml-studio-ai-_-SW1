"""Servicio de conversación colaborativa con la IA (chat compartido + propuestas confirmables)."""
from __future__ import annotations

import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction

from diagramador.asistente_ia import contenedor
from diagramador.asistente_ia.domain.contratos import ContextoConversacionIA, ResultadoIA
from diagramador.asistente_ia.domain.errores import ErrorAsistenteIA, PermisoIADenegado
from diagramador.asistente_ia.domain.politica_acciones import (
    depurar_atributos_redundantes,
    evaluar_riesgo_acciones,
    filtrar_y_validar_acciones,
)
from diagramador.asistente_ia.domain.puertos import ProgresoIA
from diagramador.asistente_ia.domain.reglas import clasificar_intencion, menciona_ia, retirar_mencion_ia, sanitizar_entrada_usuario
from diagramador.asistente_ia.infrastructure.models import (
    MensajeAsistente,
    SolicitudAccionIA,
)
from diagramador.asistente_ia.infrastructure.rag import (
    consultar_rag,
    obtener_o_actualizar_contexto_diagrama,
)
from diagramador.autenticacion import api as auth_api
from diagramador.bitacora import api as bitacora_api
from diagramador.colaboracion import api as colaboracion_api
from diagramador.diagramas import api as diagramas_api

logger = logging.getLogger(__name__)


def _normalizar_canal(canal: str | None) -> str:
    return (
        MensajeAsistente.CANAL_PRIVADO
        if str(canal or "").strip().lower() == MensajeAsistente.CANAL_PRIVADO
        else MensajeAsistente.CANAL_GRUPAL
    )


def _serializar_mensajes(diagrama_id, *, canal: str = MensajeAsistente.CANAL_GRUPAL, usuario_id=None) -> list[dict]:
    canal_norm = _normalizar_canal(canal)
    qs = MensajeAsistente.objects.filter(diagrama_id=diagrama_id, canal=canal_norm)
    if canal_norm == MensajeAsistente.CANAL_PRIVADO:
        qs = qs.filter(propietario_canal_id=usuario_id)
    mensajes = list(qs.select_related("solicitud").order_by("-fecha", "-id")[:60])
    mensajes.reverse()
    ids_usuarios = list({str(m.usuario_id) for m in mensajes if m.usuario_id})
    mapa = auth_api.listar_datos_publicos(ids_usuarios)

    salida = []
    for m in mensajes:
        autor = (
            "Asistente IA"
            if m.rol == MensajeAsistente.ROL_ASISTENTE
            else mapa.get(str(m.usuario_id), {}).get("nombre", "Colaborador")
        )
        solicitud = getattr(m, "solicitud", None)
        salida.append(
            {
                "id": str(m.id),
                "canal": m.canal,
                "rol": m.rol,
                "usuario_id": str(m.usuario_id) if m.usuario_id else None,
                "es_mio": bool(usuario_id and m.usuario_id and str(m.usuario_id) == str(usuario_id)),
                "autor_nombre": autor,
                "contenido": m.contenido,
                "motor": m.motor,
                "intencion": m.intencion,
                "proactivo": m.proactivo,
                "fecha": m.fecha.isoformat(),
                "solicitud_id": str(solicitud.id) if solicitud else None,
                "estado_acciones": solicitud.estado if solicitud else None,
                "riesgo": solicitud.riesgo if solicitud else None,
                "acciones": solicitud.acciones if solicitud else [],
            }
        )
    return salida


def listar_participantes_chat(usuario, diagrama_id) -> list[dict]:
    """Devuelve @IA y los integrantes del proyecto para autocompletado de menciones tipo WhatsApp."""
    if not colaboracion_api.puede_ver(usuario.id, diagrama_id):
        raise PermisoIADenegado("No tienes acceso a este diagrama.")
    miembros = colaboracion_api.listar_miembros_diagrama(diagrama_id)
    mapa = auth_api.listar_datos_publicos([m["usuario_id"] for m in miembros])
    participantes = [
        {
            "id": "ia",
            "nombre": "IA · Asistente UML",
            "etiqueta": "IA",
            "rol": "asistente",
            "es_ia": True,
        }
    ]
    vistos: set[str] = set()
    for m in miembros:
        uid = str(m["usuario_id"])
        if uid in vistos:
            continue
        vistos.add(uid)
        datos = mapa.get(uid, {})
        nombre = datos.get("nombre") or datos.get("correo") or "Colaborador"
        etiqueta = "".join(ch for ch in nombre.split()[0] if ch.isalnum() or ch in "_-") or "Equipo"
        participantes.append(
            {
                "id": uid,
                "nombre": nombre,
                "etiqueta": etiqueta,
                "rol": m["rol"],
                "es_ia": False,
            }
        )
    return participantes


def listar_historial_chat(usuario, diagrama_id, *, canal: str = MensajeAsistente.CANAL_GRUPAL) -> list[dict]:
    if not colaboracion_api.puede_ver(usuario.id, diagrama_id):
        raise PermisoIADenegado("No tienes acceso a este diagrama.")
    return _serializar_mensajes(diagrama_id, canal=canal, usuario_id=usuario.id)


def procesar_mensaje_chat(
    usuario,
    diagrama_id,
    texto: str,
    *,
    tipo: str = "consulta",
    canal: str = MensajeAsistente.CANAL_GRUPAL,
    emitir: ProgresoIA | None = None,
) -> dict:
    """En canal privado habla directo con la IA; en canal grupal solo si se invoca o menciona @IA."""
    if tipo not in ("consulta", "mensaje_equipo"):
        raise ErrorAsistenteIA("Tipo de mensaje no válido.")
    if not colaboracion_api.puede_ver(usuario.id, diagrama_id):
        raise PermisoIADenegado("No tienes acceso a este diagrama.")
    canal_norm = _normalizar_canal(canal)
    if canal_norm == MensajeAsistente.CANAL_PRIVADO:
        return conversar(usuario, diagrama_id, texto, canal=canal_norm, emitir=emitir)
    if tipo == "consulta" or menciona_ia(texto):
        return conversar(usuario, diagrama_id, texto, canal=canal_norm, emitir=emitir)
    contenido = texto.strip()[:2000]
    if not contenido:
        raise ErrorAsistenteIA("Escribe un mensaje para el equipo.")
    mensaje = MensajeAsistente.objects.create(
        diagrama_id=diagrama_id,
        usuario_id=usuario.id,
        canal=MensajeAsistente.CANAL_GRUPAL,
        rol=MensajeAsistente.ROL_USUARIO,
        contenido=contenido,
        intencion="chat_equipo",
    )
    return {
        "mensaje_usuario_id": str(mensaje.id),
        "modo": "equipo",
        "canal": MensajeAsistente.CANAL_GRUPAL,
        "acciones": [],
    }


def publicar_resultado_chat(diagrama_id, resultado: dict) -> None:
    """Difusión del respaldo HTTP solo para el canal grupal; el chat personal nunca se difunde."""
    if resultado.get("canal") == MensajeAsistente.CANAL_PRIVADO:
        return
    try:
        capa = get_channel_layer()
        if capa:
            async_to_sync(capa.group_send)(f"ia_{str(diagrama_id).replace('-', '')}", {
                "type": "ia.respuesta", "payload": {**resultado, "evento": "final"},
            })
    except Exception:
        logger.warning("No se pudo difundir un mensaje de chat ya guardado.")


def conversar(
    usuario,
    diagrama_id,
    texto_usuario: str,
    *,
    canal: str = MensajeAsistente.CANAL_GRUPAL,
    emitir: ProgresoIA | None = None,
) -> dict:
    resumen = diagramas_api.obtener_diagrama_resumen(diagrama_id)
    if not resumen:
        raise PermisoIADenegado("El diagrama solicitado no existe.")
    if not colaboracion_api.puede_ver(usuario.id, diagrama_id):
        raise PermisoIADenegado("No tienes acceso a este diagrama.")

    canal_norm = _normalizar_canal(canal)
    mensaje_limpio = sanitizar_entrada_usuario(texto_usuario)
    if not mensaje_limpio:
        raise PermisoIADenegado("Escribe una instrucción o pregunta para el asistente.")
    pregunta = retirar_mencion_ia(mensaje_limpio)
    if not pregunta:
        raise ErrorAsistenteIA("Escribe una pregunta después de @IA.")
    if emitir:
        emitir({"evento": "preparando", "texto": ""})

    modelo = diagramas_api.obtener_modelo(diagrama_id)
    validacion = diagramas_api.validar_modelo_actual(diagrama_id)
    revision_actual = int(resumen.get("revision") or 1)
    contexto_guardado = obtener_o_actualizar_contexto_diagrama(
        str(diagrama_id), resumen["titulo"], revision_actual, modelo, validacion=validacion
    )
    actividad = bitacora_api.actividad_reciente_diagrama(diagrama_id, limite=30)
    saludo = clasificar_intencion(pregunta) == "saludo"
    fragmentos_rag = [] if saludo else consultar_rag(pregunta, diagrama_id=str(diagrama_id), top_k=3)

    participantes_nombres = [
        p["nombre"]
        for p in listar_participantes_chat(usuario, diagrama_id)
        if not p.get("es_ia")
    ]
    contexto = ContextoConversacionIA(
        diagrama_id=str(diagrama_id),
        titulo_diagrama=resumen["titulo"],
        mensaje_usuario=pregunta,
        usuario_nombre=getattr(usuario, "nombre", "") or usuario.correo,
        canal=canal_norm,
        participantes=participantes_nombres,
        revision_diagrama=revision_actual,
        contexto_persistente=contexto_guardado,
        modelo=modelo,
        validacion=validacion,
        actividad_equipo=actividad,
        historial=_serializar_mensajes(diagrama_id, canal=canal_norm, usuario_id=usuario.id)[-10:],
        fragmentos_rag=fragmentos_rag,
    )

    if saludo:
        resultado = ResultadoIA(respuesta="¡Hola! ¿En qué te ayudo con el diagrama?", intencion="saludo")
    else:
        proveedor = contenedor.obtener_proveedor_ia()
        incremental = getattr(proveedor, "generar_respuesta_stream", None)
        resultado = incremental(contexto, emitir) if emitir and incremental else proveedor.generar_respuesta(contexto)
    if emitir:
        emitir({"evento": "validando", "texto": resultado.respuesta})

    # La llamada externa no mantiene una transacción de escritura abierta.
    # Tras recibir el resultado, revalidamos contra el modelo y permisos actuales.
    if not colaboracion_api.puede_ver(usuario.id, diagrama_id):
        raise PermisoIADenegado("Tu acceso al diagrama cambió mientras se procesaba la solicitud.")
    modelo = diagramas_api.obtener_modelo(diagrama_id)
    acciones_validas, advertencias = filtrar_y_validar_acciones(resultado.acciones, modelo)
    lote_incompleto = bool(resultado.acciones) and (
        bool(advertencias) or len(acciones_validas) != len(resultado.acciones)
    )
    if acciones_validas and not lote_incompleto:
        acciones_validas = depurar_atributos_redundantes(acciones_validas, modelo)
        try:
            diagramas_api.previsualizar_operaciones(
                modelo, [a.a_operacion_diagrama() for a in acciones_validas]
            )
            if resultado.modo != "ops":
                # Si el modelo propuso acciones 100 % válidas junto a su explicación, las ofrecemos para confirmación.
                resultado.modo = "ops"
        except diagramas_api.ErrorDiagramas as exc:
            advertencias.append(str(exc))
            acciones_validas = []
    if resultado.acciones and (advertencias or lote_incompleto):
        # Una instrucción en varias etapas no debe convertirse en otra operación parcial.
        acciones_validas = []
        resultado.modo = "question"
        detalle = " ".join(advertencias) or "Comprueba los nombres y los datos de los elementos."
        texto_previo = (resultado.respuesta or "").strip()
        promete_confirmar = any(
            p in texto_previo.lower()
            for p in ("pulsa confirmar", "propongo ", "revisa las acciones", "confirmar para aplicar")
        )
        if not texto_previo or texto_previo.startswith("No puedo aplicar") or promete_confirmar:
            resultado.respuesta = f"No puedo aplicar la propuesta: {detalle}"
        else:
            resultado.respuesta = f"{texto_previo}\n\nNo pude preparar los cambios automáticos: {detalle}"
    # Solo los usuarios con rol editor/propietario reciben propuestas ejecutables
    if acciones_validas and not colaboracion_api.puede_editar(usuario.id, diagrama_id):
        acciones_validas = []
        resultado.modo = "message"
        resultado.respuesta = "Tienes acceso de lectura. Solicita a un editor que aplique los cambios."

    if emitir:
        emitir({"evento": "guardando", "texto": resultado.respuesta})
    propietario_id = usuario.id if canal_norm == MensajeAsistente.CANAL_PRIVADO else None
    with transaction.atomic():
        msg_usuario = MensajeAsistente.objects.create(
            diagrama_id=diagrama_id,
            usuario_id=usuario.id,
            canal=canal_norm,
            propietario_canal_id=propietario_id,
            rol=MensajeAsistente.ROL_USUARIO,
            contenido=mensaje_limpio,
        )
        msg_ia = MensajeAsistente.objects.create(
            diagrama_id=diagrama_id,
            canal=canal_norm,
            propietario_canal_id=propietario_id,
            rol=MensajeAsistente.ROL_ASISTENTE,
            contenido=resultado.respuesta,
            motor=resultado.motor,
            intencion=resultado.intencion,
            proactivo=False,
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
        "mensaje_usuario_id": str(msg_usuario.id),
        "mensaje_ia_id": str(msg_ia.id),
        "canal": canal_norm,
        "modo": resultado.modo,
        "respuesta": resultado.respuesta,
        "motor": resultado.motor,
        "solicitud_id": str(solicitud.id) if solicitud else None,
        "acciones": [a.model_dump() for a in acciones_validas],
        "fuentes_rag": resultado.fuentes_rag,
    }


def obtener_salud() -> dict:
    return contenedor.estado_salud_ia()
