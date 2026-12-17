from django.urls import path

from diagramador.intercambio_xmi.features.importar_xmi import views

urlpatterns = [
    path("importar/", views.importar_xmi_view, name="importar"),
]
