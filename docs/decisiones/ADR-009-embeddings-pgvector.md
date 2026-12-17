# ADR-009 — Embeddings semánticos con respaldo local y pgvector

**Estado:** implementado, pendiente de verificar en PostgreSQL. **Fecha:** 2026-12-16.

El RAG basado únicamente en n-gramas no representa la semántica de un texto. El contenedor de IA selecciona un adaptador de embeddings real (Ollama o API compatible) con respaldo local, preservando el aislamiento entre modelos y dimensiones. El resumen de un diagrama se almacena sin llamadas HTTP durante el guardado. Se indexa semánticamente al consultar, evitando bloquear la persistencia del lienzo por un servicio remoto.

La migración añade una columna `vector` de dimensión variable nativa en PostgreSQL; la columna JSON permanece para compatibilidad SQLite y recuperación ante errores. La consulta nativa usa distancia coseno, filtrada por modelo, dimensión y diagrama visible. `PGVECTOR_ENABLED` se mantiene desactivado hasta validar la infraestructura. No se instala ni migra la base remota sin autorización. Para este volumen se usa búsqueda exacta; un índice ANN queda sujeto a mediciones y a elegir una dimensión común.
