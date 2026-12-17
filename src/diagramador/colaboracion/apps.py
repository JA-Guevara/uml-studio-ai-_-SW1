from django.apps import AppConfig


class ColaboracionConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "diagramador.colaboracion"
    verbose_name = "PAQ-03 · CU07, CU08, CU15, CU16"

    def ready(self) -> None:
        from diagramador.colaboracion import api as colaboracion_api
        from diagramador.colaboracion.infrastructure.receptores import conectar_receptores
        from diagramador.diagramas import api as diagramas_api

        conectar_receptores()
        # colaboracion implementa el puerto ControlAcceso de diagramas (sin ciclo de imports).
        diagramas_api.registrar_control_acceso(colaboracion_api)
