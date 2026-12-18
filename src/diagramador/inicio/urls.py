from django.urls import include, path

app_name = "inicio"
urlpatterns = [
    path("", include("diagramador.inicio.features.mostrar_inicio.urls")),
    path("", include("diagramador.inicio.features.administrar_plataforma.urls")),
]
