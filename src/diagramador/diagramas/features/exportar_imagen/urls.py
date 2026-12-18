"""Rutas de exportar_imagen (CU17)."""
from django.urls import path

from .views import ExportarSvgView, InformeQaView

urlpatterns = [
    path("<uuid:diagrama_id>/svg/", ExportarSvgView.as_view(), name="exportar_svg"),
    path("<uuid:diagrama_id>/informe-qa/", InformeQaView.as_view(), name="informe_qa"),
]
