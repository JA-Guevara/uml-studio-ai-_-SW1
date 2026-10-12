from django.urls import include, path

app_name = "generacion"
urlpatterns = [
    path("backend/", include("diagramador.generacion.features.generar_backend.urls")),
    path("movil/", include("diagramador.generacion.features.generar_movil.urls")),
]
