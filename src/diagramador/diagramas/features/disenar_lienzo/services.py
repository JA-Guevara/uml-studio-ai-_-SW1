"""Caso de uso disenar_lienzo (CU05): edición UML 2.5 con concurrencia (409 + bloqueos + PATCH)."""
from __future__ import annotations

from django.db import transaction
from diagramador.diagramas import api as diagramas_api
from diagramador.diagramas.domain.concurrencia import ids_elementos_modificados
from diagramador.diagramas.domain.errores import (
    ConflictoRevision,
    DiagramaNoEncontrado,
    ElementoBloqueadoError,
    ModeloUMLInvalido,
    SinPermisoDiagrama,
)
from diagramador.diagramas.domain.modelo_uml import (
    ClaseUML,
    EspecificacionMetodoUML,
    NotaUML,
    RelacionUML,
    normalizar_modelo_dict,
)
from diagramador.diagramas.domain.reglas import rechazar_relaciones_duplicadas_nuevas, validar_modelo_uml
from diagramador.diagramas.infrastructure.models import Diagrama
from diagramador.diagramas import contenedor


def _verificar_revision(diagrama: Diagrama, revision_esperada: int | None) -> None:
    if type(revision_esperada) is not int or revision_esperada < 0:
        raise ModeloUMLInvalido("Debes enviar revision_esperada como entero no negativo.")
    if revision_esperada != diagrama.revision:
        err = ConflictoRevision("El diagrama cambió. Resincroniza antes de guardar.")
        err.revision_actual = diagrama.revision
        err.modelo_actual = normalizar_modelo_dict(diagrama.lienzo).a_dict()
        raise err


def _verificar_bloqueos_servidor(diagrama_id, usuario_id, ids_elementos: set[str]) -> None:
    if not ids_elementos:
        return
    bloqueos = contenedor.control_acceso().listar_bloqueos_diagrama(diagrama_id)
    for elem_id in ids_elementos:
        bloqueo = bloqueos.get(str(elem_id))
        if bloqueo and str(bloqueo.get("usuario_id")) != str(usuario_id):
            nombre = bloqueo.get("nombre", "Otro colaborador")
            raise ElementoBloqueadoError(
                f"{nombre} está editando este elemento (bloqueo activo en servidor)."
            )


class DisenarLienzoService:
    """Coordina lectura, guardado con control optimista de revisión, operaciones atómicas y QA."""

    def obtener_para_editor(self, usuario, slug: str) -> dict:
        diagrama = (
            Diagrama.objects.filter(slug=slug, eliminado=False)
            .select_related("propietario")
            .first()
        )
        if not diagrama:
            raise DiagramaNoEncontrado("El diagrama no existe.")
        rol = contenedor.control_acceso().rol_de(usuario.pk, diagrama.id)
        if rol is None:
            raise SinPermisoDiagrama("No tienes acceso a este diagrama.")
        modelo = normalizar_modelo_dict(diagrama.lienzo)
        validacion = validar_modelo_uml(modelo)
        bloqueos = contenedor.control_acceso().listar_bloqueos_diagrama(diagrama.id)
        return {
            "diagrama": diagrama,
            "rol": rol,
            "puede_editar": rol in {"propietario", "editor"},
            "modelo": modelo.a_dict(),
            "validacion": validacion.a_dict(),
            "bloqueos": bloqueos,
        }

    def obtener_modelo_json(self, usuario, diagrama_id) -> dict:
        diagrama = Diagrama.objects.filter(pk=diagrama_id, eliminado=False).first()
        if not diagrama:
            raise DiagramaNoEncontrado("El diagrama no existe.")
        rol = contenedor.control_acceso().rol_de(usuario.pk, diagrama.id)
        if rol is None:
            raise SinPermisoDiagrama("No tienes acceso a este diagrama.")
        modelo = normalizar_modelo_dict(diagrama.lienzo)
        return {
            "diagrama_id": str(diagrama.id),
            "slug": diagrama.slug,
            "titulo": diagrama.titulo,
            "rol": rol,
            "puede_editar": rol in {"propietario", "editor"},
            "revision": diagrama.revision,
            "modelo": modelo.a_dict(),
            "validacion": validar_modelo_uml(modelo).a_dict(),
            "bloqueos": contenedor.control_acceso().listar_bloqueos_diagrama(diagrama.id),
        }

    @transaction.atomic
    def guardar_lienzo(
        self,
        usuario,
        diagrama_id,
        datos_modelo: dict,
        *,
        resumen: str = "Actualizó el lienzo UML",
        elemento_id: str | None = None,
        revision_esperada: int | None = None,
    ) -> dict:
        diagrama = Diagrama.objects.select_for_update().filter(pk=diagrama_id, eliminado=False).first()
        if not diagrama:
            raise DiagramaNoEncontrado("El diagrama no existe.")
        if not contenedor.control_acceso().puede_editar(usuario.pk, diagrama.id):
            raise SinPermisoDiagrama("Tu rol en este diagrama es de solo lectura.")

        _verificar_revision(diagrama, revision_esperada)

        try:
            modelo = normalizar_modelo_dict(datos_modelo)
        except Exception as exc:
            raise ModeloUMLInvalido(f"El modelo UML no es válido: {exc}") from exc

        # Verificación obligatoria de bloqueos en el servidor (no depende solo de `elemento_id`)
        anterior = normalizar_modelo_dict(diagrama.lienzo)
        rechazar_relaciones_duplicadas_nuevas(anterior, modelo)
        modelo_nuevo_dict = modelo.a_dict()
        ids_tocados = ids_elementos_modificados(
            anterior.a_dict(), modelo_nuevo_dict
        )
        if elemento_id:
            ids_tocados.add(str(elemento_id))
        _verificar_bloqueos_servidor(diagrama.id, usuario.pk, ids_tocados)

        diagrama.lienzo = modelo_nuevo_dict
        diagrama.revision += 1
        diagrama.save(update_fields=["lienzo", "revision", "fecha_actualizacion"])

        validacion = validar_modelo_uml(modelo)
        diagramas_api.diagrama_modificado.send(
            sender=Diagrama,
            diagrama_id=str(diagrama.id),
            usuario_id=str(usuario.pk),
            origen="ui",
            accion="GUARDAR_LIENZO",
            resumen=(resumen or "Actualizó el lienzo UML")[:200],
            revision=diagrama.revision,
            modelo=diagrama.lienzo,
            metadatos={
                "total_clases": len(modelo.clases),
                "total_relaciones": len(modelo.relaciones),
                "elementos_tocados": sorted(ids_tocados)[:10],
            },
        )
        return {
            "diagrama_id": str(diagrama.id),
            "revision": diagrama.revision,
            "modelo": diagrama.lienzo,
            "validacion": validacion.a_dict(),
        }

    @transaction.atomic
    def aplicar_operacion_elemento(
        self,
        usuario,
        diagrama_id,
        *,
        operacion: str,
        elemento_id: str | None = None,
        datos: dict | None = None,
        revision_esperada: int | None = None,
    ) -> dict:
        """Aplica un cambio atómico sobre un solo elemento sin pisar otras clases del lienzo."""
        diagrama = Diagrama.objects.select_for_update().filter(pk=diagrama_id, eliminado=False).first()
        if not diagrama:
            raise DiagramaNoEncontrado("El diagrama no existe.")
        if not contenedor.control_acceso().puede_editar(usuario.pk, diagrama.id):
            raise SinPermisoDiagrama("Tu rol en este diagrama es de solo lectura.")

        _verificar_revision(diagrama, revision_esperada)

        op = (operacion or "").strip().lower()
        payload = dict(datos or {})
        objetivo_id = str(elemento_id or payload.get("id") or "")
        if objetivo_id and op in {"mover_clase", "actualizar_clase", "eliminar_clase"}:
            _verificar_bloqueos_servidor(diagrama.id, usuario.pk, {objetivo_id})

        modelo = normalizar_modelo_dict(diagrama.lienzo)
        resumen = f"Operación {op}"

        if op == "aplicar_lote":
            # Transacción única: aplicar un conjunto de cambios por ID, nunca un snapshot ciego.
            modelo_dict = modelo.a_dict()
            cambios = payload.get("cambios", {})
            if not isinstance(cambios, dict) or set(cambios) - {"clases", "relaciones", "notas", "metadatos"}:
                raise ModeloUMLInvalido("Lote de operaciones inválido.")
            for grupo in ("clases", "relaciones", "notas"):
                delta = cambios.get(grupo, {})
                if not isinstance(delta, dict):
                    raise ModeloUMLInvalido("Delta de elementos inválido.")
                eliminar, guardar = delta.get("eliminar", []), delta.get("guardar", [])
                if not isinstance(eliminar, list) or not isinstance(guardar, list):
                    raise ModeloUMLInvalido("Debes enviar listas de elementos.")
                if any(not isinstance(e, str) or not e for e in eliminar) or any(
                    not isinstance(e, dict) or not isinstance(e.get("id"), str) or not e["id"]
                    for e in guardar
                ):
                    raise ModeloUMLInvalido("Cada elemento debe tener un identificador válido.")
                elementos = {e["id"]: e for e in modelo_dict[grupo]}
                for eid in eliminar:
                    elementos.pop(eid, None)
                for elemento in guardar:
                    elementos[elemento["id"]] = elemento
                modelo_dict[grupo] = list(elementos.values())
            if "metadatos" in cambios:
                modelo_dict["metadatos"] = cambios["metadatos"]
            try:
                modelo = normalizar_modelo_dict(modelo_dict)
            except Exception as exc:
                raise ModeloUMLInvalido("El lote no produce un modelo UML válido.") from exc
            resumen = "Aplicó cambios por elemento"
        elif op == "crear_clase":
            clase = ClaseUML.model_validate(payload)
            modelo.clases.append(clase)
            resumen = f"Creó clase {clase.nombre}"
        elif op == "mover_clase":
            clase = modelo.buscar_clase_por_id(objetivo_id)
            if not clase:
                raise ModeloUMLInvalido("La clase a mover no existe.")
            clase.x = float(payload.get("x", clase.x))
            clase.y = float(payload.get("y", clase.y))
            resumen = f"Movió clase {clase.nombre}"
        elif op == "actualizar_clase":
            clase_nueva = ClaseUML.model_validate({**payload, "id": objetivo_id or payload.get("id")})
            idx = next((i for i, c in enumerate(modelo.clases) if c.id == clase_nueva.id), None)
            if idx is None:
                raise ModeloUMLInvalido("La clase a actualizar no existe.")
            modelo.clases[idx] = clase_nueva
            resumen = f"Editó clase {clase_nueva.nombre}"
        elif op == "eliminar_clase":
            modelo.clases = [c for c in modelo.clases if c.id != objetivo_id]
            modelo.relaciones = [
                r for r in modelo.relaciones if r.origen_id != objetivo_id and r.destino_id != objetivo_id
            ]
            resumen = "Eliminó clase del lienzo"
        elif op == "guardar_relacion":
            rel = RelacionUML.model_validate(payload)
            idx = next((i for i, r in enumerate(modelo.relaciones) if r.id == rel.id), None)
            if idx is None:
                modelo.relaciones.append(rel)
                resumen = f"Creó relación {rel.tipo}"
            else:
                modelo.relaciones[idx] = rel
                resumen = f"Editó relación {rel.tipo}"
        elif op == "eliminar_relacion":
            modelo.relaciones = [r for r in modelo.relaciones if r.id != objetivo_id]
            resumen = "Eliminó relación"
        elif op == "guardar_nota":
            nota = NotaUML.model_validate(payload)
            idx = next((i for i, n in enumerate(modelo.notas) if n.id == nota.id), None)
            if idx is None:
                modelo.notas.append(nota)
                resumen = "Creó nota UML"
            else:
                modelo.notas[idx] = nota
                resumen = "Editó nota UML"
        elif op == "eliminar_nota":
            modelo.notas = [n for n in modelo.notas if n.id != objetivo_id]
            resumen = "Eliminó nota UML"
        else:
            raise ModeloUMLInvalido(f"Operación granular no soportada: {op}")

        anterior = normalizar_modelo_dict(diagrama.lienzo)
        rechazar_relaciones_duplicadas_nuevas(anterior, modelo)
        nuevo = modelo.a_dict()
        _verificar_bloqueos_servidor(
            diagrama.id, usuario.pk,
            ids_elementos_modificados(anterior.a_dict(), nuevo),
        )
        diagrama.lienzo = nuevo
        diagrama.revision += 1
        diagrama.save(update_fields=["lienzo", "revision", "fecha_actualizacion"])

        validacion = validar_modelo_uml(modelo)
        diagramas_api.diagrama_modificado.send(
            sender=Diagrama,
            diagrama_id=str(diagrama.id),
            usuario_id=str(usuario.pk),
            origen="ui",
            accion=f"OP_{op.upper()}",
            resumen=resumen[:200],
            revision=diagrama.revision,
            modelo=diagrama.lienzo,
            metadatos={"operacion": op, "elemento_id": objetivo_id},
        )
        return {
            "diagrama_id": str(diagrama.id),
            "revision": diagrama.revision,
            "modelo": diagrama.lienzo,
            "validacion": validacion.a_dict(),
        }

    @transaction.atomic
    def guardar_especificacion_metodo(
        self,
        usuario,
        diagrama_id,
        clase_id: str,
        metodo_id: str,
        datos_especificacion: dict,
    ) -> dict:
        diagrama = Diagrama.objects.select_for_update().filter(pk=diagrama_id, eliminado=False).first()
        if not diagrama:
            raise DiagramaNoEncontrado("El diagrama no existe.")
        if not contenedor.control_acceso().puede_editar(usuario.pk, diagrama.id):
            raise SinPermisoDiagrama("Tu rol en este diagrama es de solo lectura.")

        _verificar_bloqueos_servidor(diagrama.id, usuario.pk, {clase_id})

        modelo = normalizar_modelo_dict(diagrama.lienzo)
        clase = modelo.buscar_clase_por_id(clase_id)
        if not clase:
            raise ModeloUMLInvalido("La clase indicada no existe en el diagrama.")
        metodo = next((m for m in clase.metodos if m.id == metodo_id), None)
        if not metodo:
            raise ModeloUMLInvalido("El método indicado no existe en la clase.")

        espec = EspecificacionMetodoUML.model_validate(datos_especificacion)
        if espec.descripcion_funcional.strip() and espec.estado_preparacion == "vacio":
            espec.estado_preparacion = "listo"
        metodo.especificacion = espec

        diagrama.lienzo = modelo.a_dict()
        diagrama.revision += 1
        diagrama.save(update_fields=["lienzo", "revision", "fecha_actualizacion"])

        diagramas_api.diagrama_modificado.send(
            sender=Diagrama,
            diagrama_id=str(diagrama.id),
            usuario_id=str(usuario.pk),
            origen="ui",
            accion="ESPECIFICAR_METODO",
            resumen=f"Actualizó reglas de negocio en {clase.nombre}.{metodo.nombre}",
            revision=diagrama.revision,
            modelo=diagrama.lienzo,
            metadatos={"clase": clase.nombre, "metodo": metodo.nombre},
        )
        return {
            "revision": diagrama.revision,
            "especificacion": espec.model_dump(mode="json"),
            "validacion": validar_modelo_uml(modelo).a_dict(),
        }

    def validar(self, usuario, diagrama_id) -> dict:
        diagrama = Diagrama.objects.filter(pk=diagrama_id, eliminado=False).first()
        if not diagrama:
            raise DiagramaNoEncontrado("El diagrama no existe.")
        if not contenedor.control_acceso().puede_ver(usuario.pk, diagrama.id):
            raise SinPermisoDiagrama("No tienes acceso a este diagrama.")
        modelo = normalizar_modelo_dict(diagrama.lienzo)
        return validar_modelo_uml(modelo).a_dict()
