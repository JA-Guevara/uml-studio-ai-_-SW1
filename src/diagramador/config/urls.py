from django.conf import settings
from django.contrib import admin
from django.contrib.staticfiles.urls import staticfiles_urlpatterns
from django.urls import include, path

from diagramador.movil.router_api import movil_api

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("diagramador.inicio.urls")),
    path("autenticacion/", include("diagramador.autenticacion.urls")),
    path("diagramas/", include("diagramador.diagramas.urls")),
    path("colaboracion/", include("diagramador.colaboracion.urls")),
    path("asistente-ia/", include("diagramador.asistente_ia.urls")),
    path("xmi/", include("diagramador.intercambio_xmi.urls")),
    path("generacion/", include("diagramador.generacion.urls")),
    path("bitacora/", include("diagramador.bitacora.urls")),
    path("api/movil/v1/", movil_api.urls),
]

if settings.DEBUG:
    urlpatterns += staticfiles_urlpatterns()
