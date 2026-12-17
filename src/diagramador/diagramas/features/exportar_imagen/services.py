"""Caso de uso exportar_imagen (CU17): renderizado vectorial SVG fiel a UML 2.5."""
from __future__ import annotations

from diagramador.colaboracion import api as colaboracion_api
from diagramador.diagramas.domain.errores import DiagramaNoEncontrado, SinPermisoDiagrama
from diagramador.diagramas.domain.modelo_uml import normalizar_modelo_dict
from diagramador.diagramas.domain.svg import renderizar_svg_uml
from diagramador.diagramas.infrastructure.models import Diagrama


class ExportarImagenService:
    """Exporta un diagrama en formato SVG vectorial desde el servidor."""

    def exportar_svg(self, usuario, diagrama_id) -> tuple[str, str]:
        diagrama = Diagrama.objects.filter(pk=diagrama_id, eliminado=False).first()
        if not diagrama:
            raise DiagramaNoEncontrado("El diagrama no existe.")
        if not colaboracion_api.puede_ver(usuario.pk, diagrama.id):
            raise SinPermisoDiagrama("No tienes acceso a este diagrama.")
        modelo = normalizar_modelo_dict(diagrama.lienzo)
        svg = renderizar_svg_uml(modelo, titulo=diagrama.titulo)
        return svg, f"{diagrama.slug}.svg"
