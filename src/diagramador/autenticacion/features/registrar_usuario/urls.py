from django.urls import path

from .views import RegistroView, ValidarCampoRegistroView

urlpatterns = [
    path("registro/", RegistroView.as_view(), name="registrar_usuario"),
    path(
        "registro/validar/<str:campo>/",
        ValidarCampoRegistroView.as_view(),
        name="validar_campo_registro",
    ),
]
