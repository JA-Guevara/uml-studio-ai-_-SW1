# Decisiones de arquitectura (ADR)

| ADR | Decisión | Estado |
|---|---|---|
| [000](ADR-000-plantilla.md) | Plantilla para escribir ADR | — |
| [001](ADR-001-plantilla-de-app.md) | Plantilla única de app: vertical slicing + capas limpias | Aceptada |
| [002](ADR-002-usuario-propio-uuid-correo.md) | Usuario propio con UUID y login por correo | Aceptada (vigente desde 2026-10) |
| [003](ADR-003-bloqueo-por-intentos-en-cache.md) | Bloqueo por intentos fallidos en caché | Aceptada (vigente desde 2026-10) |
| [004](ADR-004-una-sola-base-postgresql.md) | Datos: PostgreSQL (relacional + JSONB + pgvector) y Redis (Streams + caché) | Aceptada |
| [005](ADR-005-ia-local-externa.md) | IA local como único servicio externo, detrás de puertos | Aceptada |
| [006](ADR-006-comunicacion-entre-apps.md) | Comunicación entre apps por `api.py` y señales | Aceptada |
| [007](ADR-007-lienzo-svg-alpine.md) | Lienzo nativo SVG y Alpine | Aceptada |
| [008](ADR-008-concurrencia-sync-offline.md) | Revisiones, fusión del lienzo y sincronización offline | Implementada; integración pendiente |
| [009](ADR-009-embeddings-pgvector.md) | RAG semántico y columna pgvector | Implementada; integración pendiente |
| [010](ADR-010-propuestas-ia-atomicas.md) | Contrato y simulación atómica de propuestas IA | Implementada; pruebas Python pendientes |
| [011](ADR-011-streaming-ia-propuesta-completa.md) | Streaming privado, cancelación y validación del JSON completo | Implementada; integración real pendiente |
| [012](ADR-012-chat-equipo-relaciones-unicas.md) | Chat humano, mención de IA y unicidad semántica de relaciones | Implementada; pruebas Django pendientes |
| [013](ADR-013-edicion-contextual-xmi.md) | Edición contextual e intercambio XMI | Implementada |
| [014](ADR-014-gestos-y-confirmacion-lienzo.md) | Interacción directa y confirmación de revisiones del lienzo | Implementada; recorrido QA |
| [015](ADR-015-transporte-ia-contexto-uml.md) | Transporte IA estable y contexto UML semántico | Implementada; recorrido QA |
| [016](ADR-016-vision-manuscrita.md) | Visión manuscrita, esquema de transcripción y parámetros Ollama | Implementada; Gemini probado con foto real |
| [017](ADR-017-capas-entre-apps-y-puertos.md) | Capas entre apps y puertos registrados (sin ciclos) | Aceptada |

Plantilla para una decisión nueva: [ADR-000](ADR-000-plantilla.md). Las versiones anteriores de 001 y 004 están en `../_archivo/2026-10-plan-autenticacion-v1/arquitectura/decisiones/`.

- [ADR-018 — Integración móvil por API versionada y visor de lectura](ADR-018-movil-integracion.md)
