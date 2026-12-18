import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "diagramador.config.settings.dev")
django_application = get_asgi_application()

from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402
from diagramador.asistente_ia.routing import (  # noqa: E402
    websocket_urlpatterns as asistente_ws_urlpatterns,
)
from diagramador.colaboracion.routing import (  # noqa: E402
    websocket_urlpatterns as colaboracion_ws_urlpatterns,
)
from diagramador.movil.infrastructure.ws_middleware import (  # noqa: E402
    TokenOOrigenWebSocketMiddleware,
)

application = ProtocolTypeRouter({
    "http": django_application,
    "websocket": TokenOOrigenWebSocketMiddleware(
        URLRouter(colaboracion_ws_urlpatterns + asistente_ws_urlpatterns)
    ),
})
