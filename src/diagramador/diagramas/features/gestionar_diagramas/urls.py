"""Rutas de gestionar_diagramas (CU04)."""
from django.urls import path

from .views import (
    AlternarPlantillaView,
    CrearDiagramaView,
    DuplicarDiagramaView,
    EliminarDiagramaView,
    ListaDiagramasView,
    RenombrarDiagramaView,
)

urlpatterns = [
    path("", ListaDiagramasView.as_view(), name="lista"),
    path("crear/", CrearDiagramaView.as_view(), name="crear"),
    path("<uuid:diagrama_id>/renombrar/", RenombrarDiagramaView.as_view(), name="renombrar"),
    path("<uuid:diagrama_id>/duplicar/", DuplicarDiagramaView.as_view(), name="duplicar"),
    path("<uuid:diagrama_id>/plantilla/", AlternarPlantillaView.as_view(), name="alternar_plantilla"),
    path("<uuid:diagrama_id>/eliminar/", EliminarDiagramaView.as_view(), name="eliminar"),
]
