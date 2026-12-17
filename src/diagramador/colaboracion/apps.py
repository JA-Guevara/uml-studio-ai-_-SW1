from django.apps import AppConfig


class ColaboracionConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "diagramador.colaboracion"
    verbose_name = "PAQ-03 · CU07, CU08, CU15, CU16"

    def ready(self) -> None:
        from diagramador.colaboracion.infrastructure.receptores import conectar_receptores

        conectar_receptores()
