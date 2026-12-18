# ADR-018 — Integración móvil por API versionada y visor de lectura

**Estado:** aceptado para esta migración, pendiente de verificación en dispositivo.

## Contexto
El Flutter de seguimiento vive fuera del repositorio Django, en `../app_movil`. El cliente del parcial anterior utilizaba proyectos, rutas y DTO diferentes; copiarlo sin adaptación rompería el nuevo monolito.

## Decisión
- Mantener `movil` como capa superior. Las rutas Ninja delegan a servicios que consumen únicamente las API públicas de las apps inferiores. Toda comunicación de teléfono, IA y permisos pasa por Django.
- Conservar el SVG del servidor como representación canónica y único visor visible en el móvil. Se retira el visor dibujado a mano de la navegación conforme al alcance PAQ-08; su código anterior se conserva sin eliminar.
- Guardar un recibo único por usuario/diagrama/id_local para reenvíos de chat, en la misma transacción de persistencia. Difundir mediante on_commit. No aplicar propuestas de IA desde el teléfono; se confirman en la web.
- Preservar tokens opacos, almacenamiento seguro y rol por diagrama. Al cambiar contraseña se verifican las credenciales con el limitador existente y se revocan los tokens móviles.

## Consecuencias
Hay una migración de esquema adicional que requiere revisión antes de aplicar. El WebSocket personal de notificaciones, la bandeja REST, el sondeo de respaldo y los avisos locales Android no equivalen a push FCM en segundo plano. No trasladar archivos Firebase o identificadores de infraestructura del proyecto anterior sin configuración aprobada del destino.


### Complemento: sincronización de cola y separación de sesiones (17-12-2026)
La cola de chat humano es un servicio de la feature chat compartido mediante la composición en `app/`, no un servicio del backend ni un import entre features. Se reintenta al iniciar sesión/restaurarla, recuperar red, reconectar el WS personal y durante el sondeo de respaldo, mientras la aplicación esté activa. La unicidad de trabajo por sesión/diagrama evita POST concurrentes de la misma cola; el identificador idempotente sigue siendo responsabilidad del contrato Django. Se guarda el recibo y elimina el pendiente en la misma transacción SQLite.

La generación de sesión local invalida operaciones antiguas antes de la purga transaccional, conservando servidor y tema. Las invalidaciones concurrentes en los controladores con caché se conservan para una segunda consulta; al recuperar el canal de colaboración se vuelve a consultar el estado canónico. No se introduce otra dependencia Flutter ni se modifica el esquema SQLite/Django. Android realmente en segundo plano/cerrado y push remoto siguen fuera de esta garantía.


### Complemento: mensajes rechazados persistentes
Los rechazos definitivos de envíos humanos se almacenan en la cola local con `error_envio` (SQLite v2, columna opcional). La sincronización automática omite estas filas, sin impedir mensajes posteriores. No se descarta texto automáticamente: chat y bandeja global permiten reactivar con el mismo identificador local o descartar con confirmación. 429, 5xx y red siguen siendo fallos temporales; el 401 invalida la sesión. El éxito del POST se distingue de la lectura posterior del historial, preservando la semántica idempotente. No se añade otra dependencia ni se modifica el contrato Django.


### Adenda - resiliencia y revocación (17-12-2026)
Los clientes móviles validan el contrato antes de confirmar una acción o reemplazar datos persistidos. Las solicitudes humanas de chat se almacenan antes del primer POST; el identificador id_local permanece estable hasta un recibo confirmado o descarte explícito. Los cierres terminales de WS no se reintentan automáticamente. El middleware Bearer valida el token en tráfico entrante y saliente de cualquier canal; el stack web de Origin/cookie se conserva. Se exige HTTPS para hosts remotos y se limita HTTP a entornos locales de desarrollo. No se amplía el alcance de consulta ni se aplican nuevas migraciones Django; véase auditoría de la app para pruebas y pendientes.
