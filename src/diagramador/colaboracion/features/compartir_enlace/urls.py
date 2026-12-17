from django.urls import path

from diagramador.colaboracion.features.compartir_enlace import views

urlpatterns = [
    path("diagramas/<uuid:diagrama_id>/compartir/", views.compartir_diagrama_view, name="compartir"),
    path("diagramas/<uuid:diagrama_id>/compartir/<uuid:enlace_id>/revocar/", views.revocar_enlace_view, name="revocar_enlace"),
    path("compartido/<str:token>/", views.vista_publica_view, name="vista_publica"),
    path("unirse/<str:token>/", views.unirse_por_enlace_view, name="unirse_enlace"),
]
