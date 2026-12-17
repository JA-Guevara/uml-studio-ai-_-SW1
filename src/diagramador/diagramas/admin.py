from django.contrib import admin

from .models import Diagrama, VersionDiagrama


@admin.register(Diagrama)
class DiagramaAdmin(admin.ModelAdmin):
    list_display = ("titulo", "slug", "propietario", "revision", "es_plantilla", "eliminado", "fecha_actualizacion")
    list_filter = ("es_plantilla", "eliminado")
    search_fields = ("titulo", "slug", "propietario__correo")


@admin.register(VersionDiagrama)
class VersionDiagramaAdmin(admin.ModelAdmin):
    list_display = ("diagrama", "numero", "nombre", "tipo", "creado_por", "fecha_creacion")
    list_filter = ("tipo",)
