from django.urls import path

from .views import AutenticacionView

urlpatterns = [
    path("login/", AutenticacionView.as_view(), name="iniciar_sesion"),
]
