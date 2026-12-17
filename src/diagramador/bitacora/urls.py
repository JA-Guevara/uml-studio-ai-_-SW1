from django.urls import include, path

app_name = "bitacora"

urlpatterns = [
    path("", include("diagramador.bitacora.features.consultar_bitacora.urls")),
]
