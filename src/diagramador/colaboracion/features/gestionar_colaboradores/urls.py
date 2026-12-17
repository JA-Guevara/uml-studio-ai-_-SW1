from django.urls import path

from diagramador.colaboracion.features.gestionar_colaboradores import views

urlpatterns = [
    # Compatibilidad con el flujo unificado de invitaciones y QR; conserva ?tab=qr.
    path("diagramas/<uuid:diagrama_id>/equipo/", views.gestionar_colaboradores_view, name="equipo"),
    path("diagramas/<uuid:diagrama_id>/colaboradores/", views.gestionar_colaboradores_view, name="colaboradores"),
    path("diagramas/<uuid:diagrama_id>/colaboradores/<uuid:colaborador_id>/rol/", views.cambiar_rol_view, name="cambiar_rol"),
    path("diagramas/<uuid:diagrama_id>/colaboradores/<uuid:colaborador_id>/retirar/", views.retirar_colaborador_view, name="retirar_colaborador"),
    path("diagramas/<uuid:diagrama_id>/invitaciones/<uuid:invitacion_id>/revocar/", views.revocar_invitacion_view, name="revocar_invitacion"),
]
