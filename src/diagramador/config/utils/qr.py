"""Códigos QR en SVG embebible (utilidad técnica compartida, sin negocio)."""
from __future__ import annotations

import io

import segno


def generar_qr_svg(contenido: str, escala: int = 4) -> str:
    """Genera un SVG limpio para cualquier URL o texto."""
    qr = segno.make(contenido or "http://127.0.0.1:8000/", error="m")
    buffer = io.BytesIO()
    qr.save(buffer, kind="svg", scale=escala, xmldecl=False, svgclass="qr-svg", dark="#0F172A", light="#FFFFFF")
    return buffer.getvalue().decode("utf-8")
