# ADR-015 — Transporte IA estable y contexto UML semántico

**Fecha:** 2026-12-17 · **Estado:** implementado, recorrido QA en navegador.

## Contexto

El registro de desarrollo reportó `redis.exceptions.TimeoutError` al esperar eventos de Channels, desconectando tanto el WebSocket del asistente como el de colaboración. El código instalado de redis-py fija `DEFAULT_SOCKET_TIMEOUT = 5` y Channels utiliza `brpop_timeout = 5` para BZPOPMIN: ambos vencimientos coinciden, sin margen para la latencia de la VM. El asistente también podía omitir datos de enumeraciones y devolver una descripción textual sin acciones al solicitar una propuesta confirmable.

## Decisión

- La capa de Channels usa un timeout de lectura mínimo de 20 s y un timeout de conexión predeterminado de 5 s. Se respeta un timeout de lectura explícito mayor y los demás parámetros de conexión. No se modifica la URL original de caché/bloqueos, credenciales, VM ni base de datos.
- Mantener el resultado final del chat visible mientras se recupera su historial persistido; evitar respuestas de historial fuera de orden y refrescarlo al perder la conexión antes de que el usuario reintente. No reenviar automáticamente consultas que podrían haberse persistido.
- Incluir literales de enumeración, PK y propiedades de atributos, especificaciones de métodos, extremos/roles de relaciones, notas y hallazgos QA en el contexto de proveedores. Declarar los límites del resumen (25 clases, 30 relaciones, 20 notas).
- Una solicitud concreta de propuesta utiliza acciones estructuradas `ops`, aun si pide esperar confirmación; una pregunta de solo lectura no genera acciones. El dominio continúa validando y simulando las acciones antes de ofrecer confirmación humana.
- Mostrar por mensaje el motor efectivo persistido, distinto del proveedor preferido configurado.

## Evidencia y límites

En el diagrama privado QA de navegador se observaron respuestas de `gemini:gemini-4-hydrogen`, `gemini:gemini-3.5-flash-lite` y `gemini:gemini-3-flash-preview`. Antes del ajuste al prompt, el modelo omitió acciones y afirmó incorrectamente que un enum no tenía valores. Después, devolvió una acción de creación de CategoriaQA confirmable y al confirmar se persistieron exactamente sus dos atributos (`id: UUID` PK, `nombre: String`), pasando de 6 a 7 clases y revisión 11 a 12; las 5 relaciones permanecieron. La siguiente consulta identificó correctamente BORRADOR, CONFIRMADO, ENVIADO y ANULADO sin modificar el modelo. Se mantuvo «Tiempo real activo» en el recorrido. No certifica estabilidad prolongada de red ni todos los proveedores; se observaron demoras por rotación. Se añaden pruebas Python de configuración/contexto y regresión Node del historial. La ejecución Python desde el entorno aislado sigue bloqueada por su intérprete base inaccesible.
