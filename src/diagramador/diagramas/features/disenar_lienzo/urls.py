"""Rutas de disenar_lienzo (CU05)."""
from django.urls import path

from .views import (
    EditorLienzoView,
    EspecificacionMetodoApiView,
    LienzoApiView,
    ValidarLienzoApiView,
)

urlpatterns = [
    path("editor/<slug:slug>/", EditorLienzoView.as_view(), name="lienzo"),
    path("api/<uuid:diagrama_id>/modelo/", LienzoApiView.as_view(), name="api_modelo"),
    path("api/<uuid:diagrama_id>/validar/", ValidarLienzoApiView.as_view(), name="api_validar"),
    path(
        "api/<uuid:diagrama_id>/clases/<str:clase_id>/metodos/<str:metodo_id>/especificacion/",
        EspecificacionMetodoApiView.as_view(),
        name="api_especificacion_metodo",
    ),
]
