"""Renderizador vectorial SVG puro para modelos UML 2.5 (sin dependencias Django)."""
from __future__ import annotations

import math
from html import escape

from diagramador.diagramas.domain.modelo_uml import ClaseUML, ModeloUML


def _calcular_alto_clase(c: ClaseUML) -> float:
    cab = 46 if (c.tipo_elemento != "clase" or c.estereotipo) else 34
    if c.tipo_elemento == "enumeracion":
        return max(90.0, cab + max(1, len(c.valores_enum)) * 18 + 16)
    atrs = max(1, len(c.atributos)) * 17
    mets = max(1, len(c.metodos)) * 17
    return max(110.0, cab + atrs + mets + 28)


def _punto_en_borde(
    caja: tuple[float, float, float, float],
    dx: float,
    dy: float,
) -> tuple[float, float]:
    """Intersección del rayo desde el centro de la caja hacia (dx, dy) con su borde."""
    x, y, w, h = caja
    cx, cy = x + w / 2, y + h / 2
    sx = (w / 2) / abs(dx) if dx != 0 else float("inf")
    sy = (h / 2) / abs(dy) if dy != 0 else float("inf")
    escala = min(sx, sy)
    return cx + dx * escala, cy + dy * escala


def _terminaciones_relacion_svg(
    tipo: str,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
) -> tuple[tuple[float, float], tuple[float, float], list[str]]:
    """Dibuja terminaciones UML como polígonos/rutas explícitas (compatible con navegadores y flutter_svg)."""
    dx, dy = x2 - x1, y2 - y1
    dist = math.hypot(dx, dy)
    if dist < 2:
        return (x1, y1), (x2, y2), []
    ux, uy = dx / dist, dy / dist
    nx, ny = -uy, ux
    ini = (x1, y1)
    fin = (x2, y2)
    figuras: list[str] = []

    if tipo in {"agregacion", "composicion"}:
        largo = min(18.0, dist / 2)
        medio = largo / 2
        ancho = 5.5
        mx, my = x1 + ux * medio, y1 + uy * medio
        px, py = x1 + ux * largo, y1 + uy * largo
        relleno = "#1e293b" if tipo == "composicion" else "#ffffff"
        puntos = (
            f"{x1:.1f},{y1:.1f} "
            f"{mx + nx * ancho:.1f},{my + ny * ancho:.1f} "
            f"{px:.1f},{py:.1f} "
            f"{mx - nx * ancho:.1f},{my - ny * ancho:.1f}"
        )
        figuras.append(
            f'<polygon points="{puntos}" fill="{relleno}" stroke="#1e293b" stroke-width="1.4"/>'
        )
        ini = (px, py)
    elif tipo in {"herencia", "realizacion"}:
        largo = min(13.0, dist / 2)
        ancho = 7.0
        bx, by = x2 - ux * largo, y2 - uy * largo
        puntos = (
            f"{x2:.1f},{y2:.1f} "
            f"{bx + nx * ancho:.1f},{by + ny * ancho:.1f} "
            f"{bx - nx * ancho:.1f},{by - ny * ancho:.1f}"
        )
        figuras.append(
            f'<polygon points="{puntos}" fill="#ffffff" stroke="#1e293b" stroke-width="1.5"/>'
        )
        fin = (bx, by)
    elif tipo in {"dirigida", "dependencia"}:
        largo = min(11.0, dist / 2)
        ancho = 5.5
        bx, by = x2 - ux * largo, y2 - uy * largo
        d = (
            f"M {bx + nx * ancho:.1f},{by + ny * ancho:.1f} "
            f"L {x2:.1f},{y2:.1f} "
            f"L {bx - nx * ancho:.1f},{by - ny * ancho:.1f}"
        )
        figuras.append(
            f'<path d="{d}" fill="none" stroke="#1e293b" stroke-width="1.6" stroke-linecap="round"/>'
        )

    return ini, fin, figuras


def renderizar_svg_uml(modelo: ModeloUML, titulo: str = "Diagrama UML") -> str:
    """Genera un SVG autocontenido con notación UML 2.5 fiel (clases, enums, notas, 7 relaciones)."""
    cajas: dict[str, tuple[float, float, float, float]] = {}
    max_x, max_y = 900.0, 560.0

    for c in modelo.clases:
        alto = _calcular_alto_clase(c)
        ancho = max(210.0, c.ancho)
        cajas[c.id] = (c.x, c.y, ancho, alto)
        max_x = max(max_x, c.x + ancho + 80)
        max_y = max(max_y, c.y + alto + 80)
    for n in modelo.notas:
        max_x = max(max_x, n.x + n.ancho + 80)
        max_y = max(max_y, n.y + n.alto + 80)

    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(max_x)}" height="{int(max_y)}" '
        f'viewBox="0 0 {int(max_x)} {int(max_y)}">',
        '<rect width="100%" height="100%" fill="#f8fafc"/>',
        f'<text x="20" y="28" font-family="Segoe UI, Arial, sans-serif" font-size="14" font-weight="700" fill="#0f172a">{escape(titulo)}</text>',
    ]

    for r in modelo.relaciones:
        if r.origen_id not in cajas or r.destino_id not in cajas:
            continue
        caja_o = cajas[r.origen_id]
        caja_d = cajas[r.destino_id]
        dash = ' stroke-dasharray="6,4"' if r.tipo in {"dependencia", "realizacion"} else ""

        if r.origen_id == r.destino_id:
            x, y, w, h = caja_o
            sx, sy = x + w, y + h * 0.3
            ex, ey = x + w * 0.72, y + h
            lx, ly = x + w + 34, y + h + 28
            partes.append(
                f'<path d="M {sx:.1f},{sy:.1f} L {lx:.1f},{sy:.1f} L {lx:.1f},{ly:.1f} '
                f'L {ex:.1f},{ly:.1f} L {ex:.1f},{ey:.1f}" fill="none" stroke="#1e293b" stroke-width="1.6"{dash}/>'
            )
            _, _, figuras = _terminaciones_relacion_svg(r.tipo, ex, ly, ex, ey)
            partes.extend(figuras)
            mx, my = lx, (sy + ly) / 2
            if r.etiqueta:
                partes.append(
                    f'<text x="{mx + 6:.1f}" y="{my:.1f}" font-family="Segoe UI, Arial, sans-serif" '
                    f'font-size="11" fill="#334155">{escape(r.etiqueta)}</text>'
                )
            continue

        cx1, cy1 = caja_o[0] + caja_o[2] / 2, caja_o[1] + caja_o[3] / 2
        cx2, cy2 = caja_d[0] + caja_d[2] / 2, caja_d[1] + caja_d[3] / 2
        dx, dy = cx2 - cx1, cy2 - cy1
        if math.hypot(dx, dy) < 1:
            continue

        p1x, p1y = _punto_en_borde(caja_o, dx, dy)
        p2x, p2y = _punto_en_borde(caja_d, -dx, -dy)
        (lx1, ly1), (lx2, ly2), figuras = _terminaciones_relacion_svg(r.tipo, p1x, p1y, p2x, p2y)

        partes.append(
            f'<line x1="{lx1:.1f}" y1="{ly1:.1f}" x2="{lx2:.1f}" y2="{ly2:.1f}" '
            f'stroke="#1e293b" stroke-width="1.6"{dash}/>'
        )
        partes.extend(figuras)

        mx, my = (p1x + p2x) / 2, (p1y + p2y) / 2
        bdist = max(1.0, math.hypot(p2x - p1x, p2y - p1y))
        ux, uy = (p2x - p1x) / bdist, (p2y - p1y) / bdist
        if r.etiqueta:
            partes.append(
                f'<text x="{mx:.1f}" y="{my - 6:.1f}" text-anchor="middle" '
                f'font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#334155">{escape(r.etiqueta)}</text>'
            )
        desp = min(22.0, bdist * 0.25)
        if r.multiplicidad_origen:
            partes.append(
                f'<text x="{p1x + ux * desp:.1f}" y="{p1y + uy * desp - 6:.1f}" text-anchor="middle" '
                f'font-family="Consolas, monospace" font-size="11" fill="#0f172a">{escape(r.multiplicidad_origen)}</text>'
            )
        if r.multiplicidad_destino:
            partes.append(
                f'<text x="{p2x - ux * desp:.1f}" y="{p2y - uy * desp - 6:.1f}" text-anchor="middle" '
                f'font-family="Consolas, monospace" font-size="11" fill="#0f172a">{escape(r.multiplicidad_destino)}</text>'
            )
        if r.clase_asociativa_id and r.clase_asociativa_id in cajas:
            xa, ya, wa, ha = cajas[r.clase_asociativa_id]
            partes.append(
                f'<line x1="{mx:.1f}" y1="{my:.1f}" x2="{xa + wa / 2:.1f}" y2="{ya + ha / 2:.1f}" '
                f'stroke="#475569" stroke-width="1.3" stroke-dasharray="5,4"/>'
            )

    for c in modelo.clases:
        x, y, w, h = cajas[c.id]
        cabecera_bg = {
            "clase": "#e6ebff",
            "interfaz": "#ddf5ea",
            "abstracta": "#fff1d6",
            "enumeracion": "#ffe9df",
        }.get(c.tipo_elemento, "#e6ebff")
        partes.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="6" '
            f'fill="#ffffff" stroke="#334155" stroke-width="1.5"/>'
        )
        alto_cab = 44 if (c.tipo_elemento != "clase" or c.estereotipo) else 32
        partes.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{alto_cab}" rx="6" '
            f'fill="{cabecera_bg}" stroke="#334155" stroke-width="1.5"/>'
        )
        cy = y + 16
        if c.tipo_elemento != "clase" or c.estereotipo:
            est = c.estereotipo or c.tipo_elemento
            partes.append(
                f'<text x="{x + w / 2:.1f}" y="{cy:.1f}" text-anchor="middle" '
                f'font-family="Segoe UI, Arial, sans-serif" font-size="10" fill="#475569">«{escape(est)}»</text>'
            )
            cy += 18
        else:
            cy = y + 21
        estilo_nom = ' font-style="italic"' if c.tipo_elemento == "abstracta" else ""
        partes.append(
            f'<text x="{x + w / 2:.1f}" y="{cy:.1f}" text-anchor="middle" '
            f'font-family="Segoe UI, Arial, sans-serif" font-size="13" font-weight="700" fill="#0f172a"{estilo_nom}>{escape(c.nombre)}</text>'
        )

        cursor_y = y + alto_cab + 18
        if c.tipo_elemento == "enumeracion":
            for val in c.valores_enum:
                partes.append(
                    f'<text x="{x + 12:.1f}" y="{cursor_y:.1f}" font-family="Consolas, monospace" font-size="11.5" fill="#1e293b">{escape(val)}</text>'
                )
                cursor_y += 18
        else:
            for a in c.atributos:
                pk = " «PK»" if a.es_clave_primaria else ""
                linea = f"{a.visibilidad} {a.nombre}: {a.tipo}{pk}"
                partes.append(
                    f'<text x="{x + 10:.1f}" y="{cursor_y:.1f}" font-family="Consolas, monospace" font-size="11" fill="#1e293b">{escape(linea)}</text>'
                )
                cursor_y += 17
            partes.append(
                f'<line x1="{x:.1f}" y1="{cursor_y - 8:.1f}" x2="{x + w:.1f}" y2="{cursor_y - 8:.1f}" stroke="#cbd5e1" stroke-width="1"/>'
            )
            cursor_y += 8
            for m in c.metodos:
                partes.append(
                    f'<text x="{x + 10:.1f}" y="{cursor_y:.1f}" font-family="Consolas, monospace" font-size="11" fill="#1e293b">{escape(m.firma())}</text>'
                )
                cursor_y += 17

    for n in modelo.notas:
        partes.append(
            f'<rect x="{n.x:.1f}" y="{n.y:.1f}" width="{n.ancho:.1f}" height="{n.alto:.1f}" rx="4" '
            f'fill="#fef9c3" stroke="#ca8a04" stroke-width="1.3"/>'
        )
        partes.append(
            f'<text x="{n.x + 10:.1f}" y="{n.y + 22:.1f}" font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#713f12">{escape(n.texto[:120])}</text>'
        )

    partes.append("</svg>")
    return "\n".join(partes)
