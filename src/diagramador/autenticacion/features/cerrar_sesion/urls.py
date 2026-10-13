from django.urls import path

from .views import CerrarSesionView

urlpatterns = [
    path("logout/", CerrarSesionView.as_view(), name="cerrar_sesion"),
]
