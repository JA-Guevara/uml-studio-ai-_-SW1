# ADR-010 — Propuestas IA completas y simuladas antes de confirmar

**Fecha:** 2026-12-16. **Estado:** implementada; pruebas Python pendientes de ejecución.

La revisión de las 21:00 detectó errores del motor determinista. Además, el contrato IA usaba `agregar_atributo`, `agregar_metodo`, `agregar_nota` y `especificar_metodo`, mientras el dominio esperaba operaciones diferentes. El formato plano también sustituía el tipo de dato de un atributo por el nombre de la operación.

Se mantiene el vocabulario IA como contrato externo y se traduce mediante `AccionPlanificada.a_operacion_diagrama()`. El envoltorio `{"tipo": operación, "datos": {...}}` preserva los datos UML. La simulación pura del dominio ejecuta cada operación sobre una copia, sin tocar la BD, y rechaza el lote entero cuando una de ellas no produce cambios o es inválida. El caso de uso de conversación ofrece solo propuestas aplicables; al confirmar se simula nuevamente bajo bloqueo de fila antes de persistir y emitir señales. Una confirmación repetida no modifica el modelo.

El tutor determinista no interpreta preguntas pedagógicas como órdenes. No se ejecuta lógica de negocio arbitraria escrita en lenguaje natural. El historial que se facilita al proveedor está acotado a ocho mensajes de 300 caracteres, además del modelo y la actividad del mismo diagrama. No se mantiene la transacción de escritura abierta durante la respuesta remota.

Consecuencia: una instrucción obsoleta, parcialmente inválida o sin efecto requiere aclaración o una nueva propuesta; no se declara aplicada silenciosamente. El análisis de lenguaje natural es una gramática finita, no una garantía de comprender todas las frases posibles.
