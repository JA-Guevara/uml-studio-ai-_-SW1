from django.urls import include, path

app_name = "intercambio_xmi"

urlpatterns = [
    path("", include("diagramador.intercambio_xmi.features.exportar_xmi.urls")),
    path("", include("diagramador.intercambio_xmi.features.importar_xmi.urls")),
]
