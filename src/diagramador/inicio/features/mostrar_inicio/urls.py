from django.urls import path

from .views import mostrar_inicio, ping

urlpatterns = [
    path("", mostrar_inicio, name="inicio"),
    path("ping/", ping, name="ping"),
]
