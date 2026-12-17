"""Sistema de estilos visuales Flutter (ThemeV2) con presets, contraste WCAG 2.1 y manifiesto UI."""
from __future__ import annotations

import re

from pydantic import BaseModel, Field, field_validator

HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _validar_hex(valor: str, respaldo: str) -> str:
    limpio = (valor or "").strip()
    if HEX_RE.match(limpio):
        return limpio.upper()
    return respaldo


class ColoresTemaFlutter(BaseModel):
    primario: str = "#2563EB"
    secundario: str = "#0EA5E9"
    fondo: str = "#F8FAFC"
    superficie: str = "#FFFFFF"
    texto: str = "#0F172A"
    texto_secundario: str = "#475569"
    error: str = "#DC2626"
    exito: str = "#059669"

    @field_validator("*")
    @classmethod
    def normalizar_hex(cls, v: str) -> str:
        return _validar_hex(v, "#2563EB")


class TemaFlutterV2(BaseModel):
    version_esquema: int = 2
    preset: str = "corporativo_azul"
    nombre_app: str = "MiAppUML"
    url_api_base: str = "http://10.0.2.2:8080/api"
    modo_oscuro: bool = False
    colores: ColoresTemaFlutter = Field(default_factory=ColoresTemaFlutter)
    tipografia: str = "Inter"
    radio_tarjetas: int = Field(default=14, ge=0, le=28)
    radio_botones: int = Field(default=10, ge=0, le=28)
    densidad: str = "estandar"  # compacta | estandar | amplia
    navegacion: str = "bottom_bar"  # bottom_bar | drawer | rail
    habilitar_voz_offline: bool = True
    habilitar_modo_offline: bool = True


PRESETS_TEMA_FLUTTER: dict[str, dict] = {
    "corporativo_azul": {
        "nombre": "Corporativo Azul (Material 3)",
        "tema": {
            "preset": "corporativo_azul",
            "modo_oscuro": False,
            "tipografia": "Inter",
            "radio_tarjetas": 14,
            "radio_botones": 10,
            "densidad": "estandar",
            "navegacion": "bottom_bar",
            "colores": {
                "primario": "#2563EB",
                "secundario": "#0EA5E9",
                "fondo": "#F8FAFC",
                "superficie": "#FFFFFF",
                "texto": "#0F172A",
                "texto_secundario": "#475569",
                "error": "#DC2626",
                "exito": "#059669",
            },
        },
    },
    "esmeralda_clinica": {
        "nombre": "Esmeralda Clínica / Salud",
        "tema": {
            "preset": "esmeralda_clinica",
            "modo_oscuro": False,
            "tipografia": "Plus Jakarta Sans",
            "radio_tarjetas": 16,
            "radio_botones": 12,
            "densidad": "amplia",
            "navegacion": "drawer",
            "colores": {
                "primario": "#047857",
                "secundario": "#0D9488",
                "fondo": "#F0FDF4",
                "superficie": "#FFFFFF",
                "texto": "#064E3B",
                "texto_secundario": "#3F6258",
                "error": "#B91C1C",
                "exito": "#15803D",
            },
        },
    },
    "grafito_oscuro": {
        "nombre": "Grafito Nocturno (Dark Pro)",
        "tema": {
            "preset": "grafito_oscuro",
            "modo_oscuro": True,
            "tipografia": "Roboto",
            "radio_tarjetas": 12,
            "radio_botones": 10,
            "densidad": "compacta",
            "navegacion": "bottom_bar",
            "colores": {
                "primario": "#60A5FA",
                "secundario": "#38BDF8",
                "fondo": "#0F172A",
                "superficie": "#1E293B",
                "texto": "#F8FAFC",
                "texto_secundario": "#94A3B8",
                "error": "#F87171",
                "exito": "#34D399",
            },
        },
    },
    "terracota_comercial": {
        "nombre": "Terracota Comercial / Ventas",
        "tema": {
            "preset": "terracota_comercial",
            "modo_oscuro": False,
            "tipografia": "Poppins",
            "radio_tarjetas": 18,
            "radio_botones": 14,
            "densidad": "estandar",
            "navegacion": "bottom_bar",
            "colores": {
                "primario": "#C2410C",
                "secundario": "#D97706",
                "fondo": "#FFFBF5",
                "superficie": "#FFFFFF",
                "texto": "#1C1917",
                "texto_secundario": "#57534E",
                "error": "#DC2626",
                "exito": "#15803D",
            },
        },
    },
}


def normalizar_tema_flutter(raw: dict | None, titulo_diagrama: str = "MiAppUML") -> TemaFlutterV2:
    datos = dict(raw or {})
    if not datos.get("nombre_app"):
        limpio = re.sub(r"[^A-Za-z0-9 ]", "", titulo_diagrama or "MiAppUML").strip()
        datos["nombre_app"] = limpio[:32] or "MiAppUML"
    return TemaFlutterV2.model_validate(datos)


def _luminancia_relativa(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def ratio_contraste_wcag(color_a: str, color_b: str) -> float:
    l1 = _luminancia_relativa(_validar_hex(color_a, "#000000"))
    l2 = _luminancia_relativa(_validar_hex(color_b, "#FFFFFF"))
    claro, oscuro = max(l1, l2), min(l1, l2)
    return round((claro + 0.05) / (oscuro + 0.05), 2)


def auditar_accesibilidad_tema(tema: TemaFlutterV2) -> dict:
    """Evalúa contrastes WCAG 2.1 AA para texto/superficie, texto/fondo y botón primario."""
    c = tema.colores
    r_texto_sup = ratio_contraste_wcag(c.texto, c.superficie)
    r_texto_fondo = ratio_contraste_wcag(c.texto, c.fondo)
    texto_en_primario = "#0F172A" if _luminancia_relativa(c.primario) > 0.45 else "#FFFFFF"
    r_primario = ratio_contraste_wcag(c.primario, texto_en_primario)

    advertencias: list[str] = []
    if r_texto_sup < 4.5:
        advertencias.append(
            f"Contraste texto/superficie bajo ({r_texto_sup}:1). WCAG AA recomienda ≥ 4.5:1."
        )
    if r_texto_fondo < 4.5:
        advertencias.append(
            f"Contraste texto/fondo bajo ({r_texto_fondo}:1). WCAG AA recomienda ≥ 4.5:1."
        )
    if r_primario < 3.0:
        advertencias.append(
            f"Contraste del color primario con su etiqueta ({r_primario}:1) es bajo (< 3.0:1)."
        )

    return {
        "aprobado_wcag_aa": len(advertencias) == 0,
        "ratio_texto_superficie": r_texto_sup,
        "ratio_texto_fondo": r_texto_fondo,
        "ratio_primario": r_primario,
        "texto_sobre_primario": texto_en_primario,
        "advertencias": advertencias,
    }


def hex_a_dart_color(hex_color: str) -> str:
    limpio = _validar_hex(hex_color, "#2563EB").lstrip("#")
    return f"Color(0xFF{limpio})"
