from django.urls import include, path

app_name = "colaboracion"

urlpatterns = [
    path("", include("diagramador.colaboracion.features.gestionar_colaboradores.urls")),
    path("", include("diagramador.colaboracion.features.responder_invitaciones.urls")),
    path("", include("diagramador.colaboracion.features.compartir_enlace.urls")),
]
