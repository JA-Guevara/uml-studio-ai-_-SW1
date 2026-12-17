from django.urls import path

from diagramador.asistente_ia.features.confirmar_acciones import views

urlpatterns = [
    path("confirmar/<uuid:diagrama_id>/", views.confirmar_acciones_view, name="confirmar"),
]
