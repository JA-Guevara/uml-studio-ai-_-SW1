from django.urls import path

from .views import RegistroView

urlpatterns = [
    path("registro/", RegistroView.as_view(), name="registrar_usuario"),
]
