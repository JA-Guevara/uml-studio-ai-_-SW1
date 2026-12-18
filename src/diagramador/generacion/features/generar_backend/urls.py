from django.urls import path

from diagramador.generacion.features.generar_backend import views

urlpatterns = [
    path("diagramas/<uuid:diagrama_id>/", views.panel_generacion_view, name="panel_generacion"),
    path("diagramas/<uuid:diagrama_id>/preflight/", views.preflight_json_view, name="preflight"),
    path("diagramas/<uuid:diagrama_id>/backend.zip", views.descargar_backend_zip_view, name="descargar_backend"),
    path("diagramas/<uuid:diagrama_id>/fullstack.zip", views.descargar_fullstack_zip_view, name="descargar_fullstack"),
    path("diagramas/<uuid:diagrama_id>/schema.sql", views.descargar_ddl_sql_view, name="descargar_ddl_sql"),
]
