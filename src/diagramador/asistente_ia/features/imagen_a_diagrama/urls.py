from django.urls import path

from diagramador.asistente_ia.features.imagen_a_diagrama import views

urlpatterns = [
    path("imagen/<uuid:diagrama_id>/", views.imagen_a_diagrama_view, name="imagen"),
]
