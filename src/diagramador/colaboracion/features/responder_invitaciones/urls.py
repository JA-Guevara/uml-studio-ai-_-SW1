from django.urls import path

from diagramador.colaboracion.features.responder_invitaciones import views

urlpatterns = [
    path("invitaciones/", views.bandeja_invitaciones_view, name="mis_invitaciones"),
    path("invitaciones/token/<str:token>/", views.ver_invitacion_token_view, name="invitacion_token"),
    path("invitaciones/<uuid:invitacion_id>/aceptar/", views.aceptar_invitacion_view, name="aceptar_invitacion"),
    path("invitaciones/<uuid:invitacion_id>/rechazar/", views.rechazar_invitacion_view, name="rechazar_invitacion"),
    path("notificaciones/resumen/", views.resumen_notificaciones_view, name="resumen_notificaciones"),
    path("notificaciones/<uuid:notificacion_id>/leida/", views.marcar_leida_view, name="marcar_notificacion"),
    path("notificaciones/leidas/", views.marcar_todas_leidas_view, name="marcar_todas_leidas"),
    path("push/suscribir/", views.suscribir_push_view, name="suscribir_push"),
]
