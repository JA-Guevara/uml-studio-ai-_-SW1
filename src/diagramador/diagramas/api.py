"""API pública de diagramas (PAQ-02): ÚNICA puerta para otras apps.

Expone funciones con contratos simples y señales públicas para colaboracion y bitacora.
"""
from __future__ import annotations

from django.db import transaction
from django.dispatch import Signal

from diagramador.diagramas.domain.concurrencia import ids_elementos_modificados
from diagramador.diagramas.domain.errores import (
    DiagramaNoEncontrado,
    VersionNoEncontrada as VersionNoEncontrada,
    ElementoBloqueadoError,
    ErrorDiagramas as ErrorDiagramas,
    SinPermisoDiagrama as SinPermisoDiagrama,
)
from diagramador.diagramas.domain.modelo_uml import normalizar_modelo_dict
from diagramador.diagramas.domain.reglas import (
    normalizar_titulo,
    previsualizar_operaciones_modelo,
    validar_modelo_uml,
)
from diagramador.diagramas.infrastructure.models import Diagrama
from diagramador.diagramas import contenedor

# Señales públicas escuchadas por colaboracion (WS / push) y bitacora (Redis Streams / SQL)
diagrama_creado = Signal()
diagrama_modificado = Signal()
version_guardada = Signal()
version_restaurada = Signal()


def _resumen(diagrama: Diagrama) -> dict:
    modelo = normalizar_modelo_dict(diagrama.lienzo)
    return {
        "id": str(diagrama.id),
        "slug": diagrama.slug,
        "titulo": diagrama.titulo,
        "descripcion": diagrama.descripcion,
        "propietario_id": str(diagrama.propietario_id),
        "revision": diagrama.revision,
        "es_plantilla": diagrama.es_plantilla,
        "total_clases": len(modelo.clases),
        "total_relaciones": len(modelo.relaciones),
        "total_notas": len(modelo.notas),
        "fecha_creacion": diagrama.fecha_creacion.isoformat(),
        "fecha_actualizacion": diagrama.fecha_actualizacion.isoformat(),
    }


def _obtener_activo(diagrama_id, *, bloquear: bool = False) -> Diagrama:
    consulta = Diagrama.objects.filter(pk=diagrama_id, eliminado=False)
    if bloquear:
        consulta = consulta.select_for_update()
    diagrama = consulta.first()
    if diagrama is None:
        raise DiagramaNoEncontrado("El diagrama solicitado no existe.")
    return diagrama


def verificar_bloqueos_mutacion(diagrama_id, usuario_id, anterior: dict, nuevo: dict) -> None:
    """Misma protección para ediciones web, IA, importación y restauración."""

    bloqueos = contenedor.control_acceso().listar_bloqueos_diagrama(diagrama_id)
    for eid in ids_elementos_modificados(anterior, nuevo):
        bloqueo = bloqueos.get(eid)
        if bloqueo and str(bloqueo.get("usuario_id")) != str(usuario_id):
            raise ElementoBloqueadoError("Otro colaborador está editando un elemento afectado.")


def obtener_diagrama_resumen(diagrama_id) -> dict | None:
    diagrama = Diagrama.objects.filter(pk=diagrama_id, eliminado=False).first()
    return _resumen(diagrama) if diagrama else None


def obtener_diagrama_por_slug(slug: str) -> dict | None:
    diagrama = Diagrama.objects.filter(slug=slug, eliminado=False).first()
    return _resumen(diagrama) if diagrama else None


def obtener_propietario_id(diagrama_id) -> str | None:
    prop_id = (
        Diagrama.objects.filter(pk=diagrama_id, eliminado=False)
        .values_list("propietario_id", flat=True)
        .first()
    )
    return str(prop_id) if prop_id else None


def obtener_modelo(diagrama_id) -> dict:
    diagrama = _obtener_activo(diagrama_id)
    return normalizar_modelo_dict(diagrama.lienzo).a_dict()


def obtener_tema_flutter(diagrama_id) -> dict:
    diagrama = _obtener_activo(diagrama_id)
    return dict(diagrama.tema_flutter or {})


@transaction.atomic
def guardar_tema_flutter(diagrama_id, tema: dict, usuario_id=None) -> dict:
    diagrama = _obtener_activo(diagrama_id, bloquear=True)
    diagrama.tema_flutter = dict(tema)
    diagrama.revision += 1
    diagrama.save(update_fields=["tema_flutter", "revision", "fecha_actualizacion"])
    diagrama_modificado.send(
        sender=Diagrama,
        diagrama_id=str(diagrama.id),
        usuario_id=str(usuario_id) if usuario_id else None,
        origen="ui",
        accion="ACTUALIZAR_TEMA_FLUTTER",
        resumen="Actualizó los estilos visuales Flutter del diagrama",
        revision=diagrama.revision,
        modelo=diagrama.lienzo,
        metadatos={"tema_flutter": diagrama.tema_flutter},
    )
    return diagrama.tema_flutter


def validar_modelo_actual(diagrama_id) -> dict:
    diagrama = _obtener_activo(diagrama_id)
    modelo = normalizar_modelo_dict(diagrama.lienzo)
    return validar_modelo_uml(modelo).a_dict()


def previsualizar_operaciones(modelo: dict, operaciones: list[dict]) -> tuple[dict, list[str]]:
    return previsualizar_operaciones_modelo(modelo, operaciones)


@transaction.atomic
def aplicar_cambios(
    diagrama_id,
    operaciones: list[dict],
    *,
    usuario_id=None,
    origen: str = "ia",
) -> dict:
    """Aplica operaciones tipadas sobre el lienzo de un diagrama y emite diagrama_modificado."""
    diagrama = _obtener_activo(diagrama_id, bloquear=True)
    modelo_actual = normalizar_modelo_dict(diagrama.lienzo)
    nuevo, resumenes = previsualizar_operaciones(modelo_actual.a_dict(), operaciones)
    verificar_bloqueos_mutacion(diagrama_id, usuario_id, normalizar_modelo_dict(diagrama.lienzo).a_dict(), nuevo)
    diagrama.lienzo = nuevo
    diagrama.revision += 1
    diagrama.save(update_fields=["lienzo", "revision", "fecha_actualizacion"])

    resumen = "; ".join(resumenes) if resumenes else "Actualizó el diagrama"
    diagrama_modificado.send(
        sender=Diagrama,
        diagrama_id=str(diagrama.id),
        usuario_id=str(usuario_id) if usuario_id else None,
        origen=origen,
        accion="APLICAR_CAMBIOS_UML",
        resumen=resumen[:200],
        revision=diagrama.revision,
        modelo=diagrama.lienzo,
        metadatos={"operaciones": len(operaciones), "resumenes": resumenes[:10]},
    )
    return {
        "diagrama_id": str(diagrama.id),
        "revision": diagrama.revision,
        "resumenes": resumenes,
        "modelo": diagrama.lienzo,
    }


@transaction.atomic
def reemplazar_modelo(
    diagrama_id,
    modelo: dict,
    *,
    usuario_id=None,
    origen: str = "xmi",
    resumen: str = "Importó un modelo UML",
) -> dict:
    diagrama = _obtener_activo(diagrama_id, bloquear=True)
    normalizado = normalizar_modelo_dict(modelo)
    nuevo = normalizado.a_dict()
    verificar_bloqueos_mutacion(diagrama_id, usuario_id, normalizar_modelo_dict(diagrama.lienzo).a_dict(), nuevo)
    diagrama.lienzo = nuevo
    diagrama.revision += 1
    diagrama.save(update_fields=["lienzo", "revision", "fecha_actualizacion"])

    diagrama_modificado.send(
        sender=Diagrama,
        diagrama_id=str(diagrama.id),
        usuario_id=str(usuario_id) if usuario_id else None,
        origen=origen,
        accion="IMPORTAR_MODELO_UML",
        resumen=resumen[:200],
        revision=diagrama.revision,
        modelo=diagrama.lienzo,
        metadatos={"total_clases": len(normalizado.clases)},
    )
    return {"diagrama_id": str(diagrama.id), "revision": diagrama.revision, "modelo": diagrama.lienzo}


@transaction.atomic
def crear_diagrama_desde_modelo(
    propietario_id,
    titulo: str,
    modelo: dict,
    descripcion: str = "",
) -> dict:
    titulo_limpio = normalizar_titulo(titulo)
    normalizado = normalizar_modelo_dict(modelo)
    diagrama = Diagrama.objects.create(
        propietario_id=propietario_id,
        titulo=titulo_limpio,
        descripcion=(descripcion or "").strip(),
        lienzo=normalizado.a_dict(),
    )
    diagrama_creado.send(
        sender=Diagrama,
        diagrama_id=str(diagrama.id),
        usuario_id=str(propietario_id),
        titulo=diagrama.titulo,
    )
    return _resumen(diagrama)


def listar_diagramas_de_usuario(usuario_id, ids_compartidos: list[str] | None = None) -> list[dict]:
    from django.db.models import Q

    filtro = Q(propietario_id=usuario_id)
    if ids_compartidos:
        filtro |= Q(id__in=ids_compartidos)
    qs = Diagrama.objects.filter(filtro, eliminado=False).distinct().order_by("-fecha_actualizacion")
    return [_resumen(d) for d in qs]


def obtener_svg_diagrama(diagrama_id) -> str:
    """Renderiza el SVG UML 2.5 de un diagrama (útil para vista pública compartida)."""
    from diagramador.diagramas.domain.svg import renderizar_svg_uml

    diagrama = _obtener_activo(diagrama_id)
    modelo = normalizar_modelo_dict(diagrama.lienzo)
    return renderizar_svg_uml(modelo, titulo=diagrama.titulo)


def listar_versiones(usuario, diagrama_id) -> list[dict]:
    """Lista las versiones guardadas de un diagrama respetando permisos del usuario."""
    from diagramador.diagramas.features.versionar_diagrama.services import VersionarDiagramaService

    datos = VersionarDiagramaService().listar(usuario, diagrama_id)
    salida = []
    for v in datos["versiones"]:
        autor = v.creado_por
        salida.append(
            {
                "id": str(v.id),
                "numero": v.numero,
                "nombre": v.nombre,
                "descripcion": v.descripcion,
                "tipo": v.tipo,
                "hash_contenido": v.hash_contenido,
                "creado_por": getattr(autor, "nombre", "") or getattr(autor, "correo", "Sistema") if autor else "Sistema",
                "fecha_creacion": v.fecha_creacion.isoformat(),
            }
        )
    return salida


# --- Registro de implementaciones de apps superiores (se llama en su AppConfig.ready) ---

def registrar_control_acceso(implementacion) -> None:
    """colaboracion entrega roles, permisos y bloqueos (puerto ControlAcceso)."""
    contenedor.registrar_control_acceso(implementacion)


def registrar_asistente_modelos(implementacion) -> None:
    """asistente_ia entrega la creación de modelos desde foto o texto (puerto AsistenteModelos)."""
    contenedor.registrar_asistente_modelos(implementacion)


def registrar_importador_xmi(implementacion) -> None:
    """intercambio_xmi entrega la lectura de archivos XMI (puerto ImportadorXMI)."""
    contenedor.registrar_importador_xmi(implementacion)


def comparar_version_actual(usuario, diagrama_id, version_id) -> dict:
    """Compara una versión del mismo diagrama con su estado presente."""
    from diagramador.diagramas.features.versionar_diagrama.services import VersionarDiagramaService

    return VersionarDiagramaService().comparar(usuario, diagrama_id, desde_version_id=version_id)
