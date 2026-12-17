"""Caso de uso versionar_diagrama (CU06): snapshots atómicos, diff y restauración."""
from __future__ import annotations

import hashlib
import json

from django.core.exceptions import ValidationError
from django.db import transaction

from diagramador.colaboracion import api as colaboracion_api
from diagramador.diagramas import api as diagramas_api
from diagramador.diagramas.domain.errores import (
    DiagramaNoEncontrado,
    SinPermisoDiagrama,
    VersionDuplicada,
    VersionNoEncontrada,
)
from diagramador.diagramas.domain.modelo_uml import normalizar_modelo_dict
from diagramador.diagramas.domain.reglas import comparar_modelos
from diagramador.diagramas.infrastructure.models import Diagrama, VersionDiagrama


def _construir_instantanea(diagrama: Diagrama) -> tuple[dict, str]:
    modelo = normalizar_modelo_dict(diagrama.lienzo).a_dict()
    instantanea = {
        "esquema": 2,
        "lienzo": modelo,
        "tema_flutter": dict(diagrama.tema_flutter or {}),
    }
    crudo = json.dumps(instantanea, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return instantanea, hashlib.sha256(crudo.encode("utf-8")).hexdigest()


class VersionarDiagramaService:
    """Gestiona versiones inmutables en PostgreSQL JSONB con comparador de diferencias."""

    def _obtener_diagrama(self, usuario, diagrama_id, *, exige_edicion: bool = False) -> tuple[Diagrama, str]:
        consulta = Diagrama.objects.filter(pk=diagrama_id, eliminado=False)
        if exige_edicion:
            consulta = consulta.select_for_update()
        diagrama = consulta.first()
        if not diagrama:
            raise DiagramaNoEncontrado("El diagrama no existe.")
        rol = colaboracion_api.rol_de(usuario.pk, diagrama.id)
        if rol is None:
            raise SinPermisoDiagrama("No tienes acceso a este diagrama.")
        if exige_edicion and rol not in {"propietario", "editor"}:
            raise SinPermisoDiagrama("Tu rol no permite guardar o restaurar versiones.")
        return diagrama, rol

    def listar(self, usuario, diagrama_id) -> dict:
        diagrama, rol = self._obtener_diagrama(usuario, diagrama_id)
        versiones = list(
            VersionDiagrama.objects.filter(diagrama=diagrama)
            .select_related("creado_por")
            .order_by("-numero")
        )
        return {
            "diagrama": diagrama,
            "rol": rol,
            "puede_editar": rol in {"propietario", "editor"},
            "es_propietario": rol == "propietario",
            "versiones": versiones,
        }

    @transaction.atomic
    def guardar_version(
        self,
        usuario,
        diagrama_id,
        *,
        nombre: str,
        descripcion: str = "",
        permitir_duplicado: bool = False,
    ) -> VersionDiagrama:
        diagrama, _ = self._obtener_diagrama(usuario, diagrama_id, exige_edicion=True)
        instantanea, hash_val = _construir_instantanea(diagrama)
        ultima = (
            VersionDiagrama.objects.filter(diagrama=diagrama)
            .order_by("-numero")
            .first()
        )
        if (
            ultima
            and ultima.tipo == VersionDiagrama.TIPO_MANUAL
            and ultima.hash_contenido == hash_val
            and not permitir_duplicado
        ):
            raise VersionDuplicada("No hay cambios nuevos desde la última versión guardada.")

        siguiente_numero = (ultima.numero + 1) if ultima else 1
        version = VersionDiagrama.objects.create(
            diagrama=diagrama,
            numero=siguiente_numero,
            nombre=" ".join(nombre.split())[:150],
            descripcion=(descripcion or "").strip(),
            tipo=VersionDiagrama.TIPO_MANUAL,
            instantanea=instantanea,
            hash_contenido=hash_val,
            creado_por=usuario,
        )
        diagramas_api.version_guardada.send(
            sender=VersionDiagrama,
            diagrama_id=str(diagrama.id),
            version_id=str(version.id),
            numero=version.numero,
            nombre=version.nombre,
            usuario_id=str(usuario.pk),
        )
        return version

    def comparar(
        self,
        usuario,
        diagrama_id,
        *,
        desde_version_id: str,
        hasta_version_id: str | None = None,
    ) -> dict:
        diagrama, _ = self._obtener_diagrama(usuario, diagrama_id)
        try:
            v_desde = VersionDiagrama.objects.filter(pk=desde_version_id, diagrama=diagrama).first()
        except (ValidationError, ValueError, TypeError) as exc:
            raise VersionNoEncontrada("La versión origen no existe.") from exc
        if not v_desde:
            raise VersionNoEncontrada("La versión origen no existe.")
        modelo_desde = normalizar_modelo_dict((v_desde.instantanea or {}).get("lienzo"))

        if hasta_version_id and hasta_version_id != "actual":
            try:
                v_hasta = VersionDiagrama.objects.filter(pk=hasta_version_id, diagrama=diagrama).first()
            except (ValidationError, ValueError, TypeError) as exc:
                raise VersionNoEncontrada("La versión destino no existe.") from exc
            if not v_hasta:
                raise VersionNoEncontrada("La versión destino no existe.")
            modelo_hasta = normalizar_modelo_dict((v_hasta.instantanea or {}).get("lienzo"))
            etiqueta_hasta = f"v{v_hasta.numero} · {v_hasta.nombre}"
        else:
            modelo_hasta = normalizar_modelo_dict(diagrama.lienzo)
            etiqueta_hasta = f"Estado actual (rev. {diagrama.revision})"

        diferencia = comparar_modelos(modelo_desde, modelo_hasta)
        return {
            "desde": f"v{v_desde.numero} · {v_desde.nombre}",
            "hasta": etiqueta_hasta,
            "diferencia": diferencia.a_dict(),
        }

    @transaction.atomic
    def restaurar(self, usuario, diagrama_id, version_id) -> VersionDiagrama:
        diagrama, rol = self._obtener_diagrama(usuario, diagrama_id, exige_edicion=True)
        if rol != "propietario":
            raise SinPermisoDiagrama("Solo el propietario puede restaurar una versión anterior.")
        objetivo = VersionDiagrama.objects.filter(pk=version_id, diagrama=diagrama).first()
        if not objetivo:
            raise VersionNoEncontrada("La versión solicitada no existe.")

        # Respaldo automático previo a la restauración
        inst_actual, hash_actual = _construir_instantanea(diagrama)
        ultima = VersionDiagrama.objects.filter(diagrama=diagrama).order_by("-numero").first()
        num_respaldo = (ultima.numero + 1) if ultima else 1
        VersionDiagrama.objects.create(
            diagrama=diagrama,
            numero=num_respaldo,
            nombre=f"Respaldo automático antes de restaurar v{objetivo.numero}",
            descripcion="Copia de seguridad creada automáticamente.",
            tipo=VersionDiagrama.TIPO_RESPALDO,
            instantanea=inst_actual,
            hash_contenido=hash_actual,
            creado_por=usuario,
        )

        inst_objetivo = objetivo.instantanea or {}
        nuevo = normalizar_modelo_dict(inst_objetivo.get("lienzo")).a_dict()
        diagramas_api.verificar_bloqueos_mutacion(
            diagrama.id, usuario.pk, normalizar_modelo_dict(diagrama.lienzo).a_dict(), nuevo
        )
        diagrama.lienzo = nuevo
        if isinstance(inst_objetivo.get("tema_flutter"), dict):
            diagrama.tema_flutter = inst_objetivo["tema_flutter"]
        diagrama.revision += 1
        diagrama.save(update_fields=["lienzo", "tema_flutter", "revision", "fecha_actualizacion"])

        diagramas_api.version_restaurada.send(
            sender=VersionDiagrama,
            diagrama_id=str(diagrama.id),
            version_id=str(objetivo.id),
            numero=objetivo.numero,
            nombre=objetivo.nombre,
            usuario_id=str(usuario.pk),
            modelo=diagrama.lienzo,
            revision=diagrama.revision,
            version_origen=str(objetivo.id),
        )
        return objetivo
