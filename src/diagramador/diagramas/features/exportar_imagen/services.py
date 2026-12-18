"""Caso de uso exportar_imagen (CU17): renderizado vectorial SVG e informe técnico QA imprimible."""
from __future__ import annotations

from django.utils import timezone

from diagramador.diagramas import contenedor
from diagramador.diagramas.domain.errores import DiagramaNoEncontrado, SinPermisoDiagrama
from diagramador.diagramas.domain.modelo_uml import normalizar_modelo_dict
from diagramador.diagramas.domain.reglas import validar_modelo_uml
from diagramador.diagramas.domain.svg import renderizar_svg_uml
from diagramador.diagramas.infrastructure.models import Diagrama


class ExportarImagenService:
    """Exporta un diagrama en formato SVG vectorial o como informe técnico QA imprimible a PDF."""

    def _cargar_diagrama(self, usuario, diagrama_id) -> Diagrama:
        diagrama = Diagrama.objects.filter(pk=diagrama_id, eliminado=False).first()
        if not diagrama:
            raise DiagramaNoEncontrado("El diagrama no existe.")
        if not contenedor.control_acceso().puede_ver(usuario.pk, diagrama.id):
            raise SinPermisoDiagrama("No tienes acceso a este diagrama.")
        return diagrama

    def exportar_svg(self, usuario, diagrama_id) -> tuple[str, str]:
        diagrama = self._cargar_diagrama(usuario, diagrama_id)
        modelo = normalizar_modelo_dict(diagrama.lienzo)
        svg = renderizar_svg_uml(modelo, titulo=diagrama.titulo)
        return svg, f"{diagrama.slug}.svg"

    def construir_informe_qa(self, usuario, diagrama_id) -> dict:
        diagrama = self._cargar_diagrama(usuario, diagrama_id)
        modelo = normalizar_modelo_dict(diagrama.lienzo)
        validacion = validar_modelo_uml(modelo)
        svg = renderizar_svg_uml(modelo, titulo=diagrama.titulo)
        por_id = {c.id: c.nombre for c in modelo.clases}

        relaciones_tabla = []
        for rel in modelo.relaciones:
            relaciones_tabla.append(
                {
                    "origen": por_id.get(rel.origen_id, rel.origen_id),
                    "destino": por_id.get(rel.destino_id, rel.destino_id),
                    "tipo": rel.tipo,
                    "mult_origen": rel.multiplicidad_origen or "—",
                    "mult_destino": rel.multiplicidad_destino or "—",
                    "rol_origen": rel.rol_origen or "",
                    "rol_destino": rel.rol_destino or "",
                    "etiqueta": rel.etiqueta or "",
                    "clase_asociativa": por_id.get(rel.clase_asociativa_id, "") if rel.clase_asociativa_id else "",
                }
            )

        resumen_qa = {
            "errores": sum(1 for h in validacion.hallazgos if h.severidad == "error"),
            "advertencias": sum(1 for h in validacion.hallazgos if h.severidad == "advertencia"),
            "sugerencias": sum(1 for h in validacion.hallazgos if h.severidad == "sugerencia"),
        }
        total_atributos = sum(len(c.atributos) for c in modelo.clases)
        total_metodos = sum(len(c.metodos) for c in modelo.clases)

        return {
            "diagrama": diagrama,
            "modelo": modelo,
            "svg": svg,
            "validacion": validacion,
            "resumen_qa": resumen_qa,
            "relaciones_tabla": relaciones_tabla,
            "total_atributos": total_atributos,
            "total_metodos": total_metodos,
            "fecha_generacion": timezone.localtime(),
            "generado_por": getattr(usuario, "nombre_completo", "") or str(usuario),
        }
