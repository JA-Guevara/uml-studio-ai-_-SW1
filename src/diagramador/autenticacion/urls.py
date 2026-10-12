from django.urls import include, path

app_name = "autenticacion"
urlpatterns = [
    path("", include("diagramador.autenticacion.features.registrar_usuario.urls")),
    path("", include("diagramador.autenticacion.features.iniciar_sesion.urls")),
    path("", include("diagramador.autenticacion.features.cerrar_sesion.urls")),
    path("", include("diagramador.autenticacion.features.iniciar_sesion_social.urls")),
    path("", include("diagramador.autenticacion.features.gestionar_perfil.urls")),
]
