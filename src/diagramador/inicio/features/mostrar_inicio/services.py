"""Servicios de la página de inicio, dashboard activo y Ficha de Entrega con QR."""
from __future__ import annotations

import io

import segno
from django.conf import settings

from diagramador.asistente_ia import api as ia_api
from diagramador.colaboracion import api as colaboracion_api
from diagramador.diagramas import api as diagramas_api


def _qr_svg(texto: str, escala: int = 4) -> str:
    qr = segno.make(texto or "http://127.0.0.1:8000/", error="m")
    buf = io.BytesIO()
    qr.save(buf, kind="svg", scale=escala, xmldecl=False, svgclass="qr-svg", dark="#0F172A", light="#FFFFFF")
    return buf.getvalue().decode("utf-8")


def obtener_resumen_espacio_trabajo(usuario) -> dict:
    compartidos = colaboracion_api.listar_diagramas_compartidos(usuario.id)
    diagramas = diagramas_api.listar_diagramas_de_usuario(usuario.id, compartidos)
    pendientes = colaboracion_api.contar_invitaciones_pendientes(usuario)
    no_leidas = colaboracion_api.contar_notificaciones_no_leidas(usuario)
    salud_ia = ia_api.estado_salud()
    return {
        "diagramas_recientes": diagramas[:6],
        "total_diagramas": len(diagramas),
        "invitaciones_pendientes": pendientes,
        "notificaciones_no_leidas": no_leidas,
        "salud_ia": salud_ia,
    }


def obtener_ficha_entrega_qr(base_url: str, usuario=None) -> dict:
    base = (base_url or "http://127.0.0.1:8000").rstrip("/")
    demo_url = getattr(settings, "PROYECTO_DEMO_URL", "") or f"{base}/"
    repo_url = getattr(settings, "PROYECTO_REPOSITORIO_URL", "") or f"{base}/ficha-qr/"
    docs_url = getattr(settings, "PROYECTO_DOCUMENTACION_URL", "") or f"{base}/ficha-qr/"
    apk_url = getattr(settings, "PROYECTO_APK_URL", "") or f"{base}/diagramas/"

    tarjetas_qr = [
        {
            "titulo": "Demo en vivo del Diagramador UML 2.5",
            "descripcion": "Acceso directo a la aplicación web colaborativa, lienzo UML 2.5 e IA.",
            "url": demo_url,
            "qr_svg": _qr_svg(demo_url, escala=4),
            "configurado": True,
        },
        {
            "titulo": "Repositorio de código fuente",
            "descripcion": "Monolito modular Django 6 + pruebas + contratos import-linter + scripts IA local.",
            "url": repo_url,
            "qr_svg": _qr_svg(repo_url, escala=4),
            "configurado": bool(getattr(settings, "PROYECTO_REPOSITORIO_URL", "")),
        },
        {
            "titulo": "Documentación técnica (UP · UML 2.5 · QA · IEEE)",
            "descripcion": "Especificación, arquitectura, ADRs, modelos de datos y evidencias de QA.",
            "url": docs_url,
            "qr_svg": _qr_svg(docs_url, escala=4),
            "configurado": bool(getattr(settings, "PROYECTO_DOCUMENTACION_URL", "")),
        },
        {
            "titulo": "App móvil Flutter (APK / Generador)",
            "descripcion": "App móvil coordinada con ThemeV2, almacenamiento offline y comandos por voz.",
            "url": apk_url,
            "qr_svg": _qr_svg(apk_url, escala=4),
            "configurado": bool(getattr(settings, "PROYECTO_APK_URL", "")),
        },
    ]

    salud_ia = ia_api.estado_salud()
    return {
        "tarjetas_qr": tarjetas_qr,
        "salud_ia": salud_ia,
        "redis_activo": bool(getattr(settings, "REDIS_ENABLED", False)),
        "pgvector_activo": bool(getattr(settings, "PGVECTOR_ENABLED", False)),
    }
