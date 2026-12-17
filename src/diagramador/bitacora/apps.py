from django.apps import AppConfig


class BitacoraConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "diagramador.bitacora"
    verbose_name = "PAQ-07 · CU18"

    def ready(self) -> None:
        from diagramador.bitacora.infrastructure.receptores import conectar_receptores

        conectar_receptores()
