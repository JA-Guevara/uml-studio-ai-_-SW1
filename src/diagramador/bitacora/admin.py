from django.contrib import admin

from diagramador.bitacora.infrastructure.models import EventoBitacora


@admin.register(EventoBitacora)
class EventoBitacoraAdmin(admin.ModelAdmin):
    list_display = ("diagrama", "usuario", "origen", "accion", "resumen", "fecha")
    list_filter = ("origen", "accion")
    search_fields = ("resumen", "diagrama__titulo", "usuario__correo")
