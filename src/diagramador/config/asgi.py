import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "diagramador.config.settings.dev")
django_application = get_asgi_application()

from channels.auth import AuthMiddlewareStack  # noqa: E402
from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402
from channels.security.websocket import AllowedHostsOriginValidator  # noqa: E402
from diagramador.asistente_ia.routing import (  # noqa: E402
    websocket_urlpatterns as asistente_ws_urlpatterns,
)
from diagramador.colaboracion.routing import (  # noqa: E402
    websocket_urlpatterns as colaboracion_ws_urlpatterns,
)

application = ProtocolTypeRouter({
    "http": django_application,
    "websocket": AllowedHostsOriginValidator(
        AuthMiddlewareStack(
            URLRouter(colaboracion_ws_urlpatterns + asistente_ws_urlpatterns)
        )
    ),
})
