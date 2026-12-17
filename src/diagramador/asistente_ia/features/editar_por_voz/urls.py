from django.urls import path

from diagramador.asistente_ia.features.editar_por_voz import views

urlpatterns = [
    path("voz/<uuid:diagrama_id>/", views.editar_por_voz_view, name="voz"),
]
