"""Caso de uso gestionar_diagramas (CU04): CRUD, búsqueda, plantillas y duplicado."""
from __future__ import annotations

from pathlib import Path

from django.db import transaction
from django.db.models import Q

from diagramador.diagramas import api as diagramas_api
from diagramador.diagramas.domain.contratos import DatosCrearDiagrama
from diagramador.diagramas.domain.errores import (
    DiagramaNoEncontrado,
    ErrorDiagramas,
    ModeloUMLInvalido,
    SinPermisoDiagrama,
)
from diagramador.diagramas.domain.modelo_uml import (
    PLANTILLAS_CATALOGO,
    ModeloUML,
    construir_plantilla,
    normalizar_modelo_dict,
)
from diagramador.diagramas.domain.reglas import (
    aplicar_operaciones_modelo,
    normalizar_titulo,
    organizar_posiciones_modelo,
)
from diagramador.diagramas.infrastructure.models import Diagrama
from diagramador.diagramas import contenedor


class GestionarDiagramasService:
    """Gestiona el ciclo de vida de los diagramas del usuario."""

    def listar(
        self,
        usuario,
        *,
        busqueda: str = "",
        filtro: str = "todos",
    ) -> list[dict]:
        ids_compartidos = contenedor.control_acceso().listar_diagramas_compartidos(usuario.pk)
        if filtro == "mios":
            qs = Diagrama.objects.filter(propietario=usuario, eliminado=False)
        elif filtro == "compartidos":
            qs = Diagrama.objects.filter(id__in=ids_compartidos, eliminado=False).exclude(
                propietario=usuario
            )
        elif filtro == "plantillas":
            qs = Diagrama.objects.filter(
                Q(propietario=usuario) | Q(id__in=ids_compartidos),
                eliminado=False,
                es_plantilla=True,
            )
        else:
            qs = Diagrama.objects.filter(
                Q(propietario=usuario) | Q(id__in=ids_compartidos),
                eliminado=False,
            )

        texto = (busqueda or "").strip()
        if texto:
            qs = qs.filter(Q(titulo__icontains=texto) | Q(descripcion__icontains=texto))

        qs = qs.select_related("propietario").distinct().order_by("-fecha_actualizacion")
        resultado = []
        for d in qs:
            modelo = normalizar_modelo_dict(d.lienzo)
            rol = contenedor.control_acceso().rol_de(usuario.pk, d.id) or (
                "propietario" if d.propietario_id == usuario.pk else "lector"
            )
            resultado.append({
                "id": str(d.id),
                "slug": d.slug,
                "titulo": d.titulo,
                "descripcion": d.descripcion,
                "propietario_nombre": d.propietario.nombre,
                "es_propietario": d.propietario_id == usuario.pk,
                "rol": rol,
                "revision": d.revision,
                "es_plantilla": d.es_plantilla,
                "total_clases": len(modelo.clases),
                "total_relaciones": len(modelo.relaciones),
                "total_versiones": d.versiones.count(),
                "fecha_actualizacion": d.fecha_actualizacion,
            })
        return resultado

    def catalogo_plantillas(self) -> list[dict]:
        return [{"clave": k, **v} for k, v in PLANTILLAS_CATALOGO.items()]

    def matriz_permisos(self) -> list[dict]:
        return contenedor.control_acceso().obtener_matriz_permisos()

    def configurar_acceso_inicial(
        self,
        usuario,
        diagrama_id,
        *,
        invitados: list[dict] | None = None,
        crear_qr: bool = False,
        tipo_enlace: str = "solo_lectura",
        rol_enlace: str = "lector",
        dias_enlace: int = 14,
    ) -> dict:
        enviadas = 0
        avisos: list[str] = []
        if invitados:
            enviadas, avisos = contenedor.control_acceso().enviar_invitaciones_iniciales(
                usuario, diagrama_id, invitados
            )
        qr_creado = False
        if crear_qr:
            token = contenedor.control_acceso().crear_enlace_inicial(
                usuario,
                diagrama_id,
                tipo=tipo_enlace,
                rol_otorgado=rol_enlace,
                dias_vigencia=dias_enlace,
            )
            qr_creado = bool(token)
        return {"invitaciones_enviadas": enviadas, "qr_creado": qr_creado, "avisos": avisos}

    @transaction.atomic
    def crear(self, usuario, datos: DatosCrearDiagrama) -> Diagrama:
        titulo = normalizar_titulo(datos.titulo)
        modelo = construir_plantilla(datos.plantilla)
        diagrama = Diagrama.objects.create(
            propietario=usuario,
            titulo=titulo,
            descripcion=(datos.descripcion or "").strip(),
            lienzo=modelo.a_dict(),
        )
        diagramas_api.diagrama_creado.send(
            sender=Diagrama,
            diagrama_id=str(diagrama.id),
            usuario_id=str(usuario.pk),
            titulo=diagrama.titulo,
        )
        return diagrama

    def _aplicar_operaciones_iniciales(self, operaciones: list[dict]) -> ModeloUML:
        modelo = ModeloUML()
        clases_con_pos_foto = 0
        for op in operaciones or []:
            datos = op.get("datos") if isinstance(op, dict) else None
            if (
                isinstance(op, dict)
                and op.get("tipo") == "crear_clase"
                and isinstance(datos, dict)
                and datos.get("origen_posicion") == "foto"
                and isinstance(datos.get("x"), (int, float))
                and isinstance(datos.get("y"), (int, float))
            ):
                clases_con_pos_foto += 1
            try:
                modelo, _ = aplicar_operaciones_modelo(modelo, [op])
            except ErrorDiagramas:
                continue
        preservar = clases_con_pos_foto >= 2 and clases_con_pos_foto == len(modelo.clases)
        return organizar_posiciones_modelo(modelo, preservar_posicion_relativa=preservar)

    def crear_desde_imagen(
        self,
        usuario,
        *,
        titulo: str = "",
        descripcion: str = "",
        imagen_bytes: bytes,
        mime: str = "image/png",
        nombre_archivo: str = "captura.png",
    ) -> tuple[Diagrama, str]:
        if not imagen_bytes:
            raise ModeloUMLInvalido("Sube una imagen o captura una foto con la cámara antes de crear.")
        if len(imagen_bytes) > 10 * 1024 * 1024:
            raise ModeloUMLInvalido("La imagen supera el límite de 10 MB.")
        base_titulo = (titulo or "").strip() or Path(nombre_archivo or "Diagrama").stem.replace("_", " ").strip()
        if len(base_titulo) < 2:
            base_titulo = "Diagrama desde foto"
        titulo_limpio = normalizar_titulo(base_titulo[:150])

        extraido = contenedor.asistente_modelos().extraer_operaciones_desde_imagen(imagen_bytes, mime or "image/png")
        if extraido.get("error"):
            raise ModeloUMLInvalido(extraido["error"])
        modelo = self._aplicar_operaciones_iniciales(extraido.get("operaciones") or [])
        if not modelo.clases:
            raise ModeloUMLInvalido("No se encontraron clases UML legibles. No se creó el proyecto.")
        esperadas = sum(op.get("tipo") in {"crear_clase", "crear_relacion"} for op in extraido.get("operaciones", []))
        if esperadas != len(modelo.clases) + len(modelo.relaciones):
            extraido.setdefault("advertencias", []).append("Algunos elementos transcritos no pudieron aplicarse; contrasta con la foto original.")
        with transaction.atomic():
            diagrama = Diagrama.objects.create(
                propietario=usuario,
                titulo=titulo_limpio,
                descripcion=(descripcion or "").strip() or f"Creado desde imagen ({extraido.get('motor', 'visión IA')})",
                lienzo=modelo.a_dict(),
            )
            contenedor.asistente_modelos().registrar_revision_desde_imagen(usuario, diagrama.id, extraido, len(modelo.clases), len(modelo.relaciones))
        diagramas_api.diagrama_creado.send(
            sender=Diagrama,
            diagrama_id=str(diagrama.id),
            usuario_id=str(usuario.pk),
            titulo=diagrama.titulo,
        )
        motor_vision = extraido.get("motor", "")
        if motor_vision == "vision_heuristica":
            aviso = (
                f"Proyecto «{diagrama.titulo}» creado en modo respaldo: el motor de visión IA no respondió "
                "a tiempo (revisa tu clave/cuota de Gemini u Ollama local). Puedes reintentar con 📷 Foto en el chat IA."
            )
        elif modelo.clases:
            aviso = (
                f"Proyecto «{diagrama.titulo}» creado desde foto ({motor_vision}): "
                f"{len(modelo.clases)} clase(s) y {len(modelo.relaciones)} relación(es)."
            )
        else:
            aviso = (
                f"Proyecto «{diagrama.titulo}» creado. La imagen no contenía clases legibles; "
                "puedes completarlas en el lienzo o pedir ayuda a @IA."
            )
        return diagrama, aviso

    @transaction.atomic
    def crear_desde_xmi(
        self,
        usuario,
        *,
        titulo: str = "",
        descripcion: str = "",
        contenido_bytes: bytes,
        nombre_archivo: str = "modelo.xmi",
    ) -> tuple[Diagrama, str]:
        if not contenido_bytes:
            raise ModeloUMLInvalido("Selecciona un archivo .xmi o .xml de Enterprise Architect.")
        if len(contenido_bytes) > 5 * 1024 * 1024:
            raise ModeloUMLInvalido("El archivo XMI supera el límite de 5 MB.")
        try:
            res = contenedor.importador_xmi().importar_modelo_xmi(contenido_bytes, nombre_archivo=nombre_archivo)
        except Exception as exc:
            raise ModeloUMLInvalido(str(exc)) from exc

        titulo_final = normalizar_titulo((titulo or "").strip() or res.get("titulo") or "Diagrama XMI")
        modelo = normalizar_modelo_dict(res.get("modelo"))
        diagrama = Diagrama.objects.create(
            propietario=usuario,
            titulo=titulo_final,
            descripcion=(descripcion or "").strip() or f"Importado desde XMI ({nombre_archivo})",
            lienzo=modelo.a_dict(),
        )
        diagramas_api.diagrama_creado.send(
            sender=Diagrama,
            diagrama_id=str(diagrama.id),
            usuario_id=str(usuario.pk),
            titulo=diagrama.titulo,
        )
        aviso = (
            f"Proyecto «{diagrama.titulo}» importado desde XMI: "
            f"{len(modelo.clases)} clase(s) y {len(modelo.relaciones)} relación(es)."
        )
        return diagrama, aviso

    @transaction.atomic
    def crear_desde_ia(
        self,
        usuario,
        *,
        titulo: str = "",
        descripcion: str = "",
        prompt_ia: str,
    ) -> tuple[Diagrama, str]:
        texto = (prompt_ia or "").strip()
        if len(texto) < 4:
            raise ModeloUMLInvalido("Describe el dominio o las clases que deseas generar con IA.")
        titulo_final = normalizar_titulo((titulo or "").strip() or "Diagrama generado con IA")
        extraido = contenedor.asistente_modelos().generar_operaciones_desde_texto(
            texto,
            titulo=titulo_final,
            usuario_nombre=getattr(usuario, "nombre", "") or usuario.correo,
        )
        modelo = self._aplicar_operaciones_iniciales(extraido.get("operaciones") or [])
        diagrama = Diagrama.objects.create(
            propietario=usuario,
            titulo=titulo_final,
            descripcion=(descripcion or "").strip() or texto[:300],
            lienzo=modelo.a_dict(),
        )
        diagramas_api.diagrama_creado.send(
            sender=Diagrama,
            diagrama_id=str(diagrama.id),
            usuario_id=str(usuario.pk),
            titulo=diagrama.titulo,
        )
        aviso = (
            f"Proyecto «{diagrama.titulo}» creado con IA: "
            f"{len(modelo.clases)} clase(s) y {len(modelo.relaciones)} relación(es)."
            if modelo.clases
            else f"Proyecto «{diagrama.titulo}» creado. Refina las clases desde el chat con @IA."
        )
        return diagrama, aviso

    def _obtener_con_permiso(self, usuario, diagrama_id, *, requiere_propietario: bool = False) -> Diagrama:
        diagrama = Diagrama.objects.filter(pk=diagrama_id, eliminado=False).first()
        if not diagrama:
            raise DiagramaNoEncontrado("El diagrama no existe.")
        rol = contenedor.control_acceso().rol_de(usuario.pk, diagrama.id)
        if requiere_propietario and diagrama.propietario_id != usuario.pk:
            raise SinPermisoDiagrama("Solo el propietario puede realizar esta acción.")
        if not requiere_propietario and rol not in {"propietario", "editor"}:
            raise SinPermisoDiagrama("No tienes permisos de edición sobre este diagrama.")
        return diagrama

    @transaction.atomic
    def renombrar(self, usuario, diagrama_id, titulo: str, descripcion: str = "") -> Diagrama:
        diagrama = self._obtener_con_permiso(usuario, diagrama_id)
        diagrama.titulo = normalizar_titulo(titulo)
        diagrama.descripcion = (descripcion or "").strip()
        diagrama.save(update_fields=["titulo", "descripcion", "fecha_actualizacion"])
        diagramas_api.diagrama_modificado.send(
            sender=Diagrama,
            diagrama_id=str(diagrama.id),
            usuario_id=str(usuario.pk),
            origen="ui",
            accion="RENOMBRAR_DIAGRAMA",
            resumen=f"Renombró el diagrama a '{diagrama.titulo}'",
            revision=diagrama.revision,
            modelo=diagrama.lienzo,
            metadatos={"titulo": diagrama.titulo},
        )
        return diagrama

    @transaction.atomic
    def duplicar(self, usuario, diagrama_id) -> Diagrama:
        origen = Diagrama.objects.filter(pk=diagrama_id, eliminado=False).first()
        if not origen:
            raise DiagramaNoEncontrado("El diagrama no existe.")
        if not contenedor.control_acceso().puede_ver(usuario.pk, origen.id):
            raise SinPermisoDiagrama("No tienes acceso a este diagrama.")
        copia = Diagrama.objects.create(
            propietario=usuario,
            titulo=f"{origen.titulo[:140]} (copia)",
            descripcion=origen.descripcion,
            lienzo=normalizar_modelo_dict(origen.lienzo).a_dict(),
            tema_flutter=dict(origen.tema_flutter or {}),
        )
        diagramas_api.diagrama_creado.send(
            sender=Diagrama,
            diagrama_id=str(copia.id),
            usuario_id=str(usuario.pk),
            titulo=copia.titulo,
        )
        return copia

    @transaction.atomic
    def alternar_plantilla(self, usuario, diagrama_id) -> Diagrama:
        diagrama = self._obtener_con_permiso(usuario, diagrama_id, requiere_propietario=True)
        diagrama.es_plantilla = not diagrama.es_plantilla
        diagrama.save(update_fields=["es_plantilla", "fecha_actualizacion"])
        return diagrama

    @transaction.atomic
    def eliminar(self, usuario, diagrama_id) -> None:
        diagrama = self._obtener_con_permiso(usuario, diagrama_id, requiere_propietario=True)
        diagrama.eliminado = True
        diagrama.save(update_fields=["eliminado", "fecha_actualizacion"])
        diagramas_api.diagrama_modificado.send(
            sender=Diagrama,
            diagrama_id=str(diagrama.id),
            usuario_id=str(usuario.pk),
            origen="ui",
            accion="ELIMINAR_DIAGRAMA",
            resumen=f"Eliminó el diagrama '{diagrama.titulo}'",
            revision=diagrama.revision,
            modelo={},
            metadatos={},
        )
