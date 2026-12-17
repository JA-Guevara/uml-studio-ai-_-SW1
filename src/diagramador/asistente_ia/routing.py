from django.urls import path

from diagramador.asistente_ia.features.conversar_asistente.consumers import (
    AsistenteIAConsumer,
)

websocket_urlpatterns = [
    path(
        "ws/asistente-ia/<uuid:diagrama_id>/",
        AsistenteIAConsumer.as_asgi(),
    ),
]
