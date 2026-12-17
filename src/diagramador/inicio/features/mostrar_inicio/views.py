"""Vistas de inicio, ping de latencia y Ficha de Entrega con QR."""
from __future__ import annotations

from django.http import JsonResponse
from django.shortcuts import render

from diagramador.inicio.features.mostrar_inicio import services

FUNCIONES = (
    {
        "icono": "clases",
        "titulo": "Lienzo UML 2.5",
        "texto": "Clases, interfaces, abstractas, enums, reglas de negocio y las 7 relaciones con multiplicidades.",
        "cus": "CU05 · CU06",
    },
    {
        "icono": "equipo",
        "titulo": "Colaboración en vivo",
        "texto": "Presencia en tiempo real, bloqueo por elemento, roles Editor/Lector y enlaces QR con vencimiento.",
        "cus": "CU07 · CU08",
    },
    {
        "icono": "chispa",
        "titulo": "Asistente IA como integrante",
        "texto": "IA local (Ollama/Whisper) con respaldo Gemini 429, propuestas confirmables, foto → UML y tutor RAG.",
        "cus": "CU09 · CU10",
    },
    {
        "icono": "intercambio",
        "titulo": "XMI con Enterprise Architect",
        "texto": "Importa y exporta XMI 1.1 sin pérdida de herencia, composición, clases asociativas ni geometría.",
        "cus": "CU11 · CU12",
    },
    {
        "icono": "servidor",
        "titulo": "Backend Spring Boot 3",
        "texto": "Entidades JPA completas con herencia y relaciones, DTOs, /api/sync, data.sql, Docker y Postman.",
        "cus": "CU13",
    },
    {
        "icono": "movil",
        "titulo": "App móvil Flutter + ThemeV2",
        "texto": "Editor visual con vista previa móvil y contraste WCAG, CRUD por voz offline y sincronización.",
        "cus": "CU14",
    },
)

PASOS = (
    {
        "titulo": "Dibuja o dicta",
        "texto": "Crea desde plantilla, importa XMI de Enterprise Architect o modela por voz, texto o foto.",
    },
    {
        "titulo": "Colabora y valida",
        "texto": "Invita al equipo, comparte por QR, audita QA en vivo y conserva historial de versiones.",
    },
    {
        "titulo": "Personaliza y genera",
        "texto": "Diseña tu estilo Flutter (ThemeV2), previsualiza el código y descarga Spring Boot + Flutter.",
    },
)


def mostrar_inicio(request):
    """Muestra la landing pública o el espacio de trabajo activo si está autenticado."""
    contexto = {
        "funciones": FUNCIONES,
        "pasos": PASOS,
    }
    if request.user.is_authenticated:
        contexto.update(services.obtener_resumen_espacio_trabajo(request.user))
    return render(request, "inicio/inicio.html", contexto)


def ficha_entrega_qr(request):
    """Ficha pública imprimible con códigos QR para defensa y entrega del proyecto."""
    base_url = request.build_absolute_uri("/").rstrip("/")
    contexto = services.obtener_ficha_entrega_qr(base_url, usuario=request.user)
    return render(request, "inicio/ficha_qr.html", contexto)


def ping(request):
    """Respuesta liviana sin autenticación para medir la latencia en el editor."""
    return JsonResponse({"ok": True})
