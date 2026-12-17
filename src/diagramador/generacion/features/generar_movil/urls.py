from django.urls import path

from diagramador.generacion.features.generar_movil import views

urlpatterns = [
    path("diagramas/<uuid:diagrama_id>/tema-flutter/", views.guardar_tema_flutter_view, name="guardar_tema_flutter"),
    path("diagramas/<uuid:diagrama_id>/flutter.zip", views.descargar_movil_zip_view, name="descargar_movil"),
]
