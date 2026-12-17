from django.urls import path

from diagramador.asistente_ia.features.conversar_asistente import views

urlpatterns = [
    path("salud/", views.salud_ia_view, name="salud"),
    path("conversar/<uuid:diagrama_id>/", views.conversar_view, name="conversar"),
]
