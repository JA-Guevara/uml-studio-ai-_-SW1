"""Vista de la página principal del Diagramador UML."""
from __future__ import annotations

from django.shortcuts import render

FUNCIONES = (
    {
        "icono": "clases",
        "titulo": "Lienzo UML 2.5",
        "texto": "Clases, interfaces, atributos, métodos, herencia, agregación y composición con multiplicidades.",
        "cus": "CU05 · CU06",
    },
    {
        "icono": "equipo",
        "titulo": "Colaboración en vivo",
        "texto": "Ve quién está conectado. Cada clase se bloquea mientras alguien la edita.",
        "cus": "CU07 · CU08",
    },
    {
        "icono": "chispa",
        "titulo": "Asistente con IA",
        "texto": "Pide cambios por texto o voz, o convierte la foto de una pizarra en diagrama.",
        "cus": "CU09 · CU10",
    },
    {
        "icono": "intercambio",
        "titulo": "XMI con Enterprise Architect",
        "texto": "Importa y exporta tus modelos sin perder clases ni relaciones.",
        "cus": "CU11 · CU12",
    },
    {
        "icono": "servidor",
        "titulo": "Backend Spring Boot",
        "texto": "Entidades JPA, DTOs, servicios, controladores, script PostgreSQL y colección Postman.",
        "cus": "CU13",
    },
    {
        "icono": "movil",
        "titulo": "App móvil Flutter",
        "texto": "CRUD por voz que funciona sin internet y sincroniza al volver la conexión.",
        "cus": "CU14",
    },
)

PASOS = (
    {
        "titulo": "Dibuja",
        "texto": "Crea el diagrama desde cero, desde una plantilla o importando un XMI.",
    },
    {
        "titulo": "Colabora",
        "texto": "Invita a tu equipo como editor o lector y trabajen a la vez.",
    },
    {
        "titulo": "Genera",
        "texto": "Descarga el backend y la app móvil listos para ejecutar.",
    },
)


def mostrar_inicio(request):
    """Muestra la página de inicio o el espacio de trabajo si está autenticado."""
    return render(
        request,
        "inicio/inicio.html",
        {
            "funciones": FUNCIONES,
            "pasos": PASOS,
        },
    )
