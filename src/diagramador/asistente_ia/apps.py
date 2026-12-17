from django.apps import AppConfig


class AsistenteIaConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "diagramador.asistente_ia"
    verbose_name = "PAQ-04 · CU11, CU12, CU13, CU14"

    def ready(self) -> None:
        from diagramador.asistente_ia.infrastructure.receptores import conectar_receptores_ia

        conectar_receptores_ia()
