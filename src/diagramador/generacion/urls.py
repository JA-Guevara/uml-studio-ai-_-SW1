from django.urls import include, path

app_name = "generacion"

urlpatterns = [
    path("", include("diagramador.generacion.features.generar_backend.urls")),
    path("", include("diagramador.generacion.features.generar_movil.urls")),
]
