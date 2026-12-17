"""Renderizador vectorial SVG puro para modelos UML 2.5 (sin dependencias Django)."""
from __future__ import annotations

from html import escape

from diagramador.diagramas.domain.modelo_uml import ClaseUML, ModeloUML


def _calcular_alto_clase(c: ClaseUML) -> float:
    cab = 46 if (c.tipo_elemento != "clase" or c.estereotipo) else 34
    if c.tipo_elemento == "enumeracion":
        return max(90.0, cab + max(1, len(c.valores_enum)) * 18 + 16)
    atrs = max(1, len(c.atributos)) * 17
    mets = max(1, len(c.metodos)) * 17
    return max(110.0, cab + atrs + mets + 28)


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
        "<defs>",
        '<marker id="tri-blanco" viewBox="0 0 14 14" refX="13" refY="7" markerWidth="12" markerHeight="12" orient="auto">'
        '<path d="M1,1 L13,7 L1,13 Z" fill="#ffffff" stroke="#1e293b" stroke-width="1.5"/></marker>',
        '<marker id="flecha-abierta" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="10" markerHeight="10" orient="auto">'
        '<path d="M1,1 L11,6 L1,11" fill="none" stroke="#1e293b" stroke-width="1.6"/></marker>',
        '<marker id="rombo-blanco" viewBox="0 0 16 12" refX="1" refY="6" markerWidth="14" markerHeight="10" orient="auto">'
        '<path d="M1,6 L8,1 L15,6 L8,11 Z" fill="#ffffff" stroke="#1e293b" stroke-width="1.4"/></marker>',
        '<marker id="rombo-negro" viewBox="0 0 16 12" refX="1" refY="6" markerWidth="14" markerHeight="10" orient="auto">'
        '<path d="M1,6 L8,1 L15,6 L8,11 Z" fill="#1e293b" stroke="#1e293b" stroke-width="1.4"/></marker>',
        "</defs>",
        '<rect width="100%" height="100%" fill="#f8fafc"/>',
        f'<text x="20" y="28" font-family="Segoe UI, Arial, sans-serif" font-size="14" font-weight="700" fill="#0f172a">{escape(titulo)}</text>',
    ]

    for r in modelo.relaciones:
        if r.origen_id not in cajas or r.destino_id not in cajas:
            continue
        x1, y1, w1, h1 = cajas[r.origen_id]
        x2, y2, w2, h2 = cajas[r.destino_id]
        cx1, cy1 = x1 + w1 / 2, y1 + h1 / 2
        cx2, cy2 = x2 + w2 / 2, y2 + h2 / 2

        dash = ' stroke-dasharray="6,4"' if r.tipo in {"dependencia", "realizacion"} else ""
        m_end = ""
        m_start = ""
        if r.tipo in {"herencia", "realizacion"}:
            m_end = ' marker-end="url(#tri-blanco)"'
        elif r.tipo in {"dirigida", "dependencia"}:
            m_end = ' marker-end="url(#flecha-abierta)"'
        elif r.tipo == "agregacion":
            m_start = ' marker-start="url(#rombo-blanco)"'
        elif r.tipo == "composicion":
            m_start = ' marker-start="url(#rombo-negro)"'

        partes.append(
            f'<line x1="{cx1:.1f}" y1="{cy1:.1f}" x2="{cx2:.1f}" y2="{cy2:.1f}" '
            f'stroke="#1e293b" stroke-width="1.6"{dash}{m_start}{m_end}/>'
        )
        mx, my = (cx1 + cx2) / 2, (cy1 + cy2) / 2
        if r.etiqueta:
            partes.append(
                f'<text x="{mx:.1f}" y="{my - 6:.1f}" text-anchor="middle" '
                f'font-family="Segoe UI, Arial, sans-serif" font-size="11" fill="#334155">{escape(r.etiqueta)}</text>'
            )
        if r.multiplicidad_origen:
            partes.append(
                f'<text x="{cx1 + (cx2 - cx1) * 0.2:.1f}" y="{cy1 + (cy2 - cy1) * 0.2 - 6:.1f}" '
                f'font-family="Consolas, monospace" font-size="11" fill="#0f172a">{escape(r.multiplicidad_origen)}</text>'
            )
        if r.multiplicidad_destino:
            partes.append(
                f'<text x="{cx1 + (cx2 - cx1) * 0.8:.1f}" y="{cy1 + (cy2 - cy1) * 0.8 - 6:.1f}" '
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
