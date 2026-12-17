from django.urls import path

from diagramador.bitacora.features.consultar_bitacora import views

urlpatterns = [
    path("", views.bitacora_sistema_view, name="sistema"),
    path("diagramas/<uuid:diagrama_id>/", views.consultar_bitacora_view, name="consultar"),
]
