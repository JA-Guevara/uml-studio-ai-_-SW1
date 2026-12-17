from django.urls import include, path

app_name = "diagramas"
urlpatterns = [
    path("", include("diagramador.diagramas.features.gestionar_diagramas.urls")),
    path("lienzo/", include("diagramador.diagramas.features.disenar_lienzo.urls")),
    path("versiones/", include("diagramador.diagramas.features.versionar_diagrama.urls")),
    path("exportar/", include("diagramador.diagramas.features.exportar_imagen.urls")),
]
