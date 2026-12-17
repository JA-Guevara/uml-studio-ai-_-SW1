# ADR-008 — Revisiones del lienzo y confirmación de sincronización offline

**Estado:** implementado, pendiente de integración transversal. **Fecha:** 2026-12-16.

## Contexto

Guardar el modelo completo sin revisión puede perder cambios simultáneos. Una respuesta HTTP exitosa a un lote offline tampoco prueba que todas sus operaciones se hayan persistido.

## Decisión

- Mantener una revisión monotónica del diagrama, exigir la revisión esperada y aplicar lotes por elemento bajo bloqueo de fila. Validar los bloqueos de colaboración para clases y extremos de relaciones en servidor, con notificación posterior al commit.
- Fusionar en el editor base, cambios locales y remoto. Cambios independientes se conservan; el conflicto sobre un mismo elemento se presenta al usuario. La restauración de una versión y las acciones IA también afectan la revisión.
- Persistir los datos y su cola en la misma transacción SQLite. Consumir la cola FIFO con `queueId` único por operación y verificar entidad, `syncId`, `queueId` y estado antes de quitar una operación. Conservar borrados pendientes hasta su confirmación.
- El backend generado ejecuta cada operación dentro de su propia transacción JPA. CREATE usa `syncId` para idempotencia, UPDATE exige registro existente, DELETE no lo recrea; cada operación devuelve su resultado.

## Consecuencias

La API del lienzo rechaza clientes antiguos sin revisión (400) y revisiones obsoletas (409). La cola prioriza no perder datos sobre avanzar tras un rechazo: los errores pendientes requieren corregirse y reintentar. El contrato requiere regenerar ambos productos; no mezclar la app Flutter anterior con el backend nuevo. La confirmación de red no reemplaza las pruebas de reconexión, dispositivos múltiples y relaciones dependientes.
