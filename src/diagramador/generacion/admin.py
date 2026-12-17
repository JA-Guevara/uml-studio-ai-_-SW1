from django.contrib import admin

from diagramador.generacion.infrastructure.models import ArtefactoGenerado


@admin.register(ArtefactoGenerado)
class ArtefactoGeneradoAdmin(admin.ModelAdmin):
    list_display = ("diagrama", "tipo", "canonical_hash", "total_archivos", "fecha_creacion")
    list_filter = ("tipo",)
