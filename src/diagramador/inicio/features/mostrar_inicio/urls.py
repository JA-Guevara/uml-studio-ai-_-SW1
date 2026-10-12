from django.urls import path
from .views import mostrar_inicio

urlpatterns = [path("", mostrar_inicio, name="inicio")]
