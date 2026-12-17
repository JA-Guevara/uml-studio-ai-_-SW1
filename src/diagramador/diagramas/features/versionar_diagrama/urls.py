"""Rutas de versionar_diagrama (CU06)."""
from django.urls import path

from .views import (
    CompararVersionesApiView,
    GuardarVersionView,
    HistorialVersionesView,
    RestaurarVersionView,
)

urlpatterns = [
    path("<uuid:diagrama_id>/", HistorialVersionesView.as_view(), name="versiones"),
    path("<uuid:diagrama_id>/guardar/", GuardarVersionView.as_view(), name="guardar_version"),
    path(
        "<uuid:diagrama_id>/restaurar/<uuid:version_id>/",
        RestaurarVersionView.as_view(),
        name="restaurar_version",
    ),
    path("<uuid:diagrama_id>/comparar/", CompararVersionesApiView.as_view(), name="comparar_versiones"),
]
