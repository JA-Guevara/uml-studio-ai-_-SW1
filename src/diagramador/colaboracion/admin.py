from django.contrib import admin

from diagramador.colaboracion.infrastructure.models import (
    ColaboradorDiagrama,
    EnlaceCompartido,
    InvitacionColaboracion,
    Notificacion,
    SuscripcionPush,
)


@admin.register(ColaboradorDiagrama)
class ColaboradorDiagramaAdmin(admin.ModelAdmin):
    list_display = ("diagrama", "usuario", "rol", "fecha_ingreso")
    list_filter = ("rol",)
    search_fields = ("usuario__correo", "diagrama__titulo")


@admin.register(InvitacionColaboracion)
class InvitacionColaboracionAdmin(admin.ModelAdmin):
    list_display = ("diagrama", "correo_destino", "rol", "estado", "expira_en")
    list_filter = ("estado", "rol")
    search_fields = ("correo_destino", "diagrama__titulo")


@admin.register(EnlaceCompartido)
class EnlaceCompartidoAdmin(admin.ModelAdmin):
    list_display = ("diagrama", "tipo", "rol_otorgado", "activo", "usos_actuales", "expira_en")
    list_filter = ("tipo", "activo")


@admin.register(Notificacion)
class NotificacionAdmin(admin.ModelAdmin):
    list_display = ("usuario", "tipo", "titulo", "leida", "fecha_creacion")
    list_filter = ("tipo", "leida")


@admin.register(SuscripcionPush)
class SuscripcionPushAdmin(admin.ModelAdmin):
    list_display = ("usuario", "activa", "fecha_creacion")
    list_filter = ("activa",)
