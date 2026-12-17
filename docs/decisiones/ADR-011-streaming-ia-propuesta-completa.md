# ADR-011 — Streaming privado de la respuesta IA y confirmación atómica

**Fecha:** 2026-12-16. **Estado:** implementado; pendiente de integración real con proveedores y Django.

## Decisión

Mantener el contrato estructurado `ResultadoIA` para las propuestas. El puerto incremental emite eventos de progreso y texto provisional; Ollama usa NDJSON y los proveedores compatibles con Chat Completions, LM Studio y Gemini nativo usan SSE. Se acumula la respuesta hasta el final, se comprueba la señal de terminación y se valida el JSON completo. No se envía el contenido de `acciones` en un fragmento. Si un modelo falla o el formato de streaming no es aceptado, se limpia el borrador y se conserva el modo de respuesta completa o el proveedor de respaldo.

El consumer WebSocket ejecuta la consulta en una tarea separada, con una única consulta activa por conexión. El identificador correlaciona progreso y finalización. Antes de emitir fragmentos se vuelve a verificar acceso; solo el usuario que inició la consulta recibe el progreso y el resultado persistido se difunde al equipo. La cancelación marca un evento cooperativo comprobado al recibir fragmentos o antes de guardar; no puede deshacer una transacción ya completada ni interrumpir inmediatamente una espera HTTP sin datos. La UI no vuelve a enviar consultas automáticamente después de una desconexión.

## Consecuencias

La experiencia de streaming no equivale a una propuesta ejecutable ni a una garantía de proveedor disponible. Hay límite de tamaño y tiempo del flujo, y se mantienen las pruebas de contrato de la ronda anterior. Se necesita probar las APIs reales, latencia, interrupciones y cancelación con navegador y dos usuarios.

Referencias de protocolos: [Ollama streaming](https://docs.ollama.com/api/streaming), [Gemini OpenAI-compatible](https://ai.google.dev/gemini-api/docs/openai), [Gemini generate content](https://ai.google.dev/api/generate-content).
