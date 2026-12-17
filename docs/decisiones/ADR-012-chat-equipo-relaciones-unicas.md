# ADR-012 - Chat humano con invocación explícita de IA y unicidad semántica de relaciones

**Fecha:** 2026-12-16. **Estado:** implementado; pendiente de repetir pruebas Django.

## Decisiones

- El chat del lienzo envía `tipo: mensaje_equipo` por defecto. Registra un mensaje de usuario y difunde el evento final, sin ejecutar proveedores, RAG ni propuestas. La mención `@IA` o el botón Preguntar a IA envían una consulta explícita; el texto mostrado incluye la mención y la pregunta entregada al proveedor la excluye. Voz y tutor mantienen la invocación explícita. Las solicitudes anteriores sin `tipo` conservan el contrato de consulta directa por compatibilidad. Los saludos dirigidos a IA reciben una respuesta breve local, sin consulta externa. La IA sigue apareciendo en la presencia y su estado se distingue del envío humano.
- Ambos caminos usan el historial persistido y el mismo grupo WebSocket. El respaldo HTTP también publica el resultado final. Los borradores del streaming continúan privados, y la simulación/confirmación de propuestas permanece obligatoria. El observador proactivo sigue siendo una capacidad independiente.
- La identidad de una relación no depende de su id ni de la multiplicidad. Para asociación no dirigida se normaliza el orden de extremos y roles. Las relaciones con significado distinto pueden coexistir con roles, etiquetas o clase asociativa diferentes; en herencia y realización no se admiten dos vínculos con los mismos extremos. PUT, PATCH, operaciones IA y la paleta impiden agregar duplicados. Los modelos heredados/importados se conservan, QA señala sus duplicados y pueden repararse sin borrar información automáticamente.

## Consecuencias

No se requiere migración de modelos. El cliente de chat web no invoca IA para conversaciones humanas, mientras las integraciones anteriores pueden seguir consumiendo la API de consulta directa. Las relaciones que ya existían duplicadas no son eliminadas automáticamente. La validación de estas decisiones requiere repetir pytest y realizar una sesión con dos navegadores.
