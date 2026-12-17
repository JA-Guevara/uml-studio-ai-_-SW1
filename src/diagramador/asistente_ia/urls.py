from django.urls import include, path

app_name = "asistente_ia"

urlpatterns = [
    path("", include("diagramador.asistente_ia.features.conversar_asistente.urls")),
    path("", include("diagramador.asistente_ia.features.confirmar_acciones.urls")),
    path("", include("diagramador.asistente_ia.features.editar_por_voz.urls")),
    path("", include("diagramador.asistente_ia.features.imagen_a_diagrama.urls")),
]
