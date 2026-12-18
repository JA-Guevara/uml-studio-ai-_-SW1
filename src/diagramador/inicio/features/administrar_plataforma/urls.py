from django.urls import path

from .views import (
    actualizar_usuario_admin_view,
    crear_usuario_admin_view,
    panel_administracion_view,
)

urlpatterns = [
    path("administracion/", panel_administracion_view, name="administracion"),
    path("administracion/usuarios/crear/", crear_usuario_admin_view, name="admin_crear_usuario"),
    path(
        "administracion/usuarios/<uuid:usuario_id>/actualizar/",
        actualizar_usuario_admin_view,
        name="admin_actualizar_usuario",
    ),
]
