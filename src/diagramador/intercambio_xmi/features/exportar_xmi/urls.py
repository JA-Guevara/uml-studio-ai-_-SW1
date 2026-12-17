from django.urls import path

from diagramador.intercambio_xmi.features.exportar_xmi import views

urlpatterns = [
    path("exportar/<uuid:diagrama_id>/", views.exportar_xmi_view, name="exportar"),
    path("exportar/<uuid:diagrama_id>/preview/", views.preview_xmi_view, name="preview"),
]
