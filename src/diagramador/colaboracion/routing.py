from django.urls import path

from diagramador.colaboracion.features.editar_tiempo_real.consumers import (
    DiagramaColaboracionConsumer,
)

websocket_urlpatterns = [
    path(
        "ws/colaboracion/<uuid:diagrama_id>/",
        DiagramaColaboracionConsumer.as_asgi(),
    ),
]
