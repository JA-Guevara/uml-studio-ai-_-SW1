# ADR-007 · Lienzo UML 2.5 en SVG nativo + Alpine.js en lugar de AntV X6

- **Fecha:** 2026-12-16
- **Estado:** Aceptada
- **Reemplaza:** mención inicial de AntV X6 en borradores previos de arquitectura

## Contexto
El proyecto es un monolito modular en Django con plantillas SSR, HTMX y Alpine.js locales (sin pipeline de Node/Vite/Webpack en producción). El lienzo UML necesita notación UML 2.5 fiel (4 tipos de clasificadores, 7 marcadores de relación, clase asociativa, cursores remotos, candados de bloqueo en tiempo real y exportación SVG idéntica en servidor).

## Decisión
Implementar el editor interactivo directamente en **SVG nativo + Alpine.js** (`diagramas/static/diagramas/lienzo/editor_uml.js` + `diagramas/templates/diagramas/lienzo.html`), compartiendo exactamente las mismas coordenadas y geometría con el renderizador SVG puro del dominio (`diagramas/domain/svg.py`).

## Consecuencias
- **Positivas:** cero paso de compilación JS/npm en despliegue, paridad visual 1:1 entre edición interactiva, vista pública compartida y exportación SVG/PNG, integración directa con los tokens `--color-*` de Interfaz v2 (claro/oscuro) y control granular de eventos (`PATCH /operacion/` + WebSockets).
- **Negativas:** el ruteo ortogonal automático avanzado queda como mejora futura (hoy las líneas conectan bordes/centros con etiquetas y multiplicidades claras).
