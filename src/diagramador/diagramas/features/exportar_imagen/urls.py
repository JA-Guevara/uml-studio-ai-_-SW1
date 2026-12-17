"""Rutas de exportar_imagen (CU17)."""
from django.urls import path

from .views import ExportarSvgView

urlpatterns = [
    path("<uuid:diagrama_id>/svg/", ExportarSvgView.as_view(), name="exportar_svg"),
]
