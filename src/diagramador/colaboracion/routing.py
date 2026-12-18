from django.urls import path

from diagramador.colaboracion.features.editar_tiempo_real.consumers import (
    DiagramaColaboracionConsumer,
)
from diagramador.colaboracion.features.responder_invitaciones.consumers import (
    NotificacionesUsuarioConsumer,
)

websocket_urlpatterns = [
    path(
        "ws/colaboracion/<uuid:diagrama_id>/",
        DiagramaColaboracionConsumer.as_asgi(),
    ),
    path(
        "ws/notificaciones/",
        NotificacionesUsuarioConsumer.as_asgi(),
    ),
]
