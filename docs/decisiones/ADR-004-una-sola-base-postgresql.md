# ADR-004 · Arquitectura de datos políglota limpia: PostgreSQL (JSONB + pgvector) y Redis (Streams + caché)

- Estado: aceptada (actualizada el 2026-12-16 para cubrir requisitos NoSQL y vectoriales del 2.º parcial)
- Fecha: 2026-12-16

## Contexto
`parcialsw` repartió los datos entre PostgreSQL, MongoDB y Redis con outbox y reconciliación. Eso provocó 13 incidentes graves, un error 500 al crear versiones y una migración destructiva. Sin embargo, la rúbrica del 2.º parcial evalúa el uso de modelos NoSQL, registro de cambios y base vectorial.

## Decisión
- **PostgreSQL** es la única fuente de verdad transaccional, aprovechando tres modelos en un solo motor atómico:
  1. **Relacional:** usuarios, diagramas, colaboradores, invitaciones, enlaces compartidos, notificaciones, solicitudes de IA, artefactos y respaldo de bitácora.
  2. **Documental (JSONB):** contenido completo del lienzo UML 2.5, especificaciones de métodos, snapshots de versiones y configuración `ThemeV2` de estilos Flutter.
  3. **Vectorial (`pgvector` opcional con respaldo coseno en Python):** indexación semántica del diagrama y guía UML para el RAG del asistente y el modo tutor.
- **Redis** cumple el rol NoSQL de baja latencia:
  1. **Redis Streams:** proyección del registro de cambios en vivo (`bitacora`), con fallback transparente a PostgreSQL cuando `REDIS_ENABLED=false`.
  2. **Clave-valor con TTL:** bloqueos por elemento en edición colaborativa, contadores de intentos de acceso y cooldowns de rotación de IA ante 429.
  3. **Channels:** difusión WebSocket de cambios, presencia y cursores.

## Consecuencias
- Cero transacciones partidas ni outbox entre dos motores de verdad.
- En desarrollo local sin Redis ni PostgreSQL, todo degrada limpiamente a SQLite + LocMem + InMemoryChannelLayer.
- Se cubren todos los criterios de datos de la rúbrica con 2 motores en lugar de 3.
