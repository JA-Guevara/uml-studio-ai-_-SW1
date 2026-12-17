from django.apps import AppConfig


class AsistenteIaConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "diagramador.asistente_ia"
    verbose_name = "PAQ-04 · CU09, CU10"

    def ready(self) -> None:
        from diagramador.asistente_ia import api as asistente_ia_api
        from diagramador.asistente_ia.infrastructure.receptores import conectar_receptores_ia
        from diagramador.diagramas import api as diagramas_api

        conectar_receptores_ia()
        # asistente_ia implementa el puerto AsistenteModelos de diagramas (crear desde foto o texto).
        diagramas_api.registrar_asistente_modelos(asistente_ia_api)
