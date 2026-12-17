"""Servicio de edición por voz: transcribe audio con Whisper local y delega al chat IA."""
from __future__ import annotations

from diagramador.asistente_ia import contenedor
from diagramador.asistente_ia.domain.errores import AudioInvalido, PermisoIADenegado
from diagramador.asistente_ia.features.conversar_asistente import (
    services as conversar_services,
)
from diagramador.colaboracion import api as colaboracion_api


def procesar_comando_voz(
    usuario,
    diagrama_id,
    *,
    audio_bytes: bytes | None = None,
    nombre_archivo: str = "comando.wav",
    mime: str = "audio/wav",
    texto_transcrito: str = "",
    canal: str = "grupal",
) -> dict:
    if not colaboracion_api.puede_editar(usuario.id, diagrama_id):
        raise PermisoIADenegado("Solo editores y propietarios pueden editar por voz.")

    texto = (texto_transcrito or "").strip()
    fuente_voz = "navegador"
    if not texto:
        if not audio_bytes:
            raise AudioInvalido("Envía un archivo de audio o un texto transcrito.")
        transcriptor = contenedor.obtener_transcriptor_voz()
        texto = transcriptor.transcribir(audio_bytes, nombre_archivo, mime)
        fuente_voz = transcriptor.nombre

    resultado = conversar_services.conversar(usuario, diagrama_id, texto, canal=canal)
    conversar_services.publicar_resultado_chat(diagrama_id, resultado)
    resultado["transcripcion"] = texto
    resultado["fuente_voz"] = fuente_voz
    return resultado
