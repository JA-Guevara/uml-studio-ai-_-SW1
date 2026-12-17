from django.urls import path

from .views import ficha_entrega_qr, mostrar_inicio, ping

urlpatterns = [
    path("", mostrar_inicio, name="inicio"),
    path("ficha-qr/", ficha_entrega_qr, name="ficha_qr"),
    path("ping/", ping, name="ping"),
]
