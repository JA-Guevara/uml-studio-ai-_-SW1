from django.urls import path

from .views import buscar_usuarios_view

urlpatterns = [
    path("usuarios/buscar/", buscar_usuarios_view, name="buscar_usuarios"),
]
