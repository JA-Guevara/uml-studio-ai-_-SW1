from django.contrib import admin

from diagramador.asistente_ia.infrastructure.models import (
    DocumentoConocimiento,
    MensajeAsistente,
    SolicitudAccionIA,
)


@admin.register(MensajeAsistente)
class MensajeAsistenteAdmin(admin.ModelAdmin):
    list_display = ("diagrama", "rol", "motor", "proactivo", "fecha")
    list_filter = ("rol", "proactivo", "motor")


@admin.register(SolicitudAccionIA)
class SolicitudAccionIAAdmin(admin.ModelAdmin):
    list_display = ("diagrama", "estado", "riesgo", "fecha_creacion")
    list_filter = ("estado", "riesgo")


@admin.register(DocumentoConocimiento)
class DocumentoConocimientoAdmin(admin.ModelAdmin):
    list_display = ("clave", "titulo", "actualizado")
    search_fields = ("clave", "titulo", "contenido")
