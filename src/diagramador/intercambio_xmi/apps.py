from django.apps import AppConfig


class IntercambioXmiConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "diagramador.intercambio_xmi"
    verbose_name = "PAQ-05 · CU11, CU12"

    def ready(self) -> None:
        from diagramador.diagramas import api as diagramas_api
        from diagramador.intercambio_xmi import api as intercambio_xmi_api

        diagramas_api.registrar_importador_xmi(intercambio_xmi_api)
