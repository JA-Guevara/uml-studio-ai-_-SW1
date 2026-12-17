# Seguimiento de requisitos — revisión de las 21:00 del 16-12-2026

Referencia: catálogo RF01–RF39 compartido por el usuario. La auditoría de las 21:00 reportó 60 pruebas aprobadas, 1 omitida y cuatro modelos Spring Boot compilados/arrancados con CRUD y sincronización. La presente intervención modifica IA, colaboración, XMI y pruebas; no vuelve a certificar esas ejecuciones previas.

| RF / pendiente | Corrección incorporada | Evidencia aún necesaria |
|---|---|---|
| RF10 / reglas de negocio | El tutor distingue especificación UML y lógica Java ejecutable; las acciones para especificar un método se traducen correctamente al dominio | Diseñar contratos ejecutables (pre/postcondiciones estructuradas) antes de generar lógica de negocio arbitraria |
| RF11, RF14 | Pruebas Node del editor pasan (5) | Recorrido visual en navegador: zoom, paneo, undo/redo, PNG |
| RF17–RF20 | Revalidación de roles durante WebSocket, rechazo de cursores inválidos y liberación de bloqueos al degradar editor a lector; nuevas pruebas de cambio de rol, revocación y retiro | Ejecutar pytest y navegador con dos usuarios |
| RF22–RF23 | Se conservan los últimos 60 mensajes, contexto reciente limitado, análisis sin transacción de escritura durante la llamada al proveedor | Ejecutar prueba HTTP de conversación y confirmar propuesta |
| RF23 | Tipos explícitos, nombres compuestos, inferencia booleana corregida, composición con cuantificador, métodos con parámetros, eliminación de atributos/métodos, traducción de operaciones al dominio y simulación atómica antes de proponer y confirmar | Ejecutar casos parametrizados; lenguaje arbitrario sigue requiriendo proveedor LLM |
| RF24–RF25 | Voz e imagen comparten validación de propuestas; una imagen inválida no crea propuestas parciales | Audio y fotos reales, proveedores reales |
| RF26–RF27 | Tutor determinista de asociaciones, herencia, multiplicidades, atributos, métodos y avisos QA sin requerir RAG ni LLM | Ejecutar pruebas tutor y recorrido de tour |
| RF28–RF29 | El RAG no mezcla espacios vectoriales incompatibles; el proveedor rechaza arreglos de acciones malformados | Ejecutar embeddings, rotación 429, transcripción y visión reales; pgvector en PostgreSQL |
| RF30–RF31 | XML con DTD/entidades rechazado explícitamente; límite 10 MB; nueva prueba roundtrip de composición y PK | Ejecutar pruebas XMI, validar archivos reales EA sin DTD |
| RF33–RF36 | Sin cambio en plantillas de generación en esta intervención; se mantiene evidencia histórica de los cuatro modelos auditados | Regenerar y compilar ZIP, Flutter analyze/test, Android físico y reconexión |
| RF37 | Nueva prueba de eventos por diagrama y resumen de autor | Ejecutar con SQLite y después Redis autorizado |
| Infraestructura | `tests/` raíz recuperado con pruebas optativas de lectura (PostgreSQL SELECT, Redis PING, pgvector opcional). Ruta de IA local documentada correctamente | No ejecutar contra VM sin autorización, confirmar reglas de firewall y conectividad |
| Streaming | WebSocket transporta respuestas completas; no se confunde con streaming de tokens | Implementar transporte incremental seguro sin aplicar JSON incompleto; probar cancelación y recuperación |
| Git | Cambios locales preservados | Revisar diff, acordar repositorio remoto y realizar commits por módulo |

## Pruebas nuevas

- `asistente_ia/tests/test_reglas_y_contrato.py`: comandos concretos del catálogo, aplicación de atributos y métodos, eliminación, tutor, rechazo de lotes parciales y respuestas LLM malformadas.
- `asistente_ia/tests/test_flujo_ia.py`: conversación, confirmar/rechazar, repetición, permisos y UUID inválido.
- `colaboracion/tests/test_permisos_equipo.py`: invitaciones, roles, retiro y sesión WebSocket abierta tras cambio de acceso.
- `intercambio_xmi/tests/test_xmi_roundtrip.py`: composición, PK y rechazo de XML inseguro.
- `bitacora/tests/test_actividad.py`: persistencia, aislamiento y aportes.
- `tests/test_postgresql_connection.py`, `tests/test_redis_connection.py`: pruebas optativas, nunca incluidas en la suite predeterminada.

**Resultado de esta intervención:** Ruff correcto, 5 pruebas Node aprobadas. El intérprete Python del entorno aún es inaccesible desde la cuenta aislada de esta sesión: las nuevas pruebas Python están escritas pero no ejecutadas. Usar el script `deploy/verificar_entrega.ps1` desde la sesión local y volver a actualizar este registro con los resultados.

## Ronda posterior — streaming y producto móvil

| Requisito | Nueva implementación | Verificación |
|---|---|---|
| RF22–RF23, RF28 | Streaming NDJSON/SSE real para los cuatro adaptadores; borrador privado, cancelación, respaldo no incremental, JSON final estricto y correlación por consulta | 2 nuevas pruebas Node aprobadas; pruebas Python y proveedores reales pendientes |
| RF35 | Selección explícita de registro para actualizar/borrar por voz, corrección de intención, refresco al inicio/al cambiar de entidad, protección de caché malformada, diagnóstico de sincronización y validación de URL | 6 comprobaciones Dart de interpretación y 4 de sincronización con memoria/transporte simulado; sintaxis de 6 plantillas. Flutter/Android y SQLite FFI completos pendientes |
| RF33–RF36 | Escape de etiquetas y descripciones en Dart/XML/YAML, prueba optativa `flutter create`, analyze/test y APK; script de verificación restaurado | Ruff y sintaxis PowerShell correctos; generación y SDK completo pendientes de Python accesible |

La entrega requiere repetir las pruebas de Django y de los ZIP desde el entorno local. No se cambió `.env`, no se aplicaron migraciones en la VM y no se realizó commit ni publicación remota.

## Ronda de correcciones — auditoría del 16-12-2026 21:50

Evidencia de la auditoría recibida: 102 pruebas Python aprobadas, 3 fallidas, 2 omitidas y 7 Node aprobadas. Esta ronda modifica esa versión; no atribuirle los resultados históricos sin repetir las pruebas.

| RF | Corrección | Evidencia de esta ronda |
|---|---|---|
| RF15-RF17 | Panel y bandeja resuelven UUID de propietario/remitente con el API público de autenticación y una consulta por lote. Prueba de ambas pantallas, además de las dos pruebas de permisos existentes. | Ruff limpio; Django pendiente |
| RF08/RF12 | QA detecta duplicados; bloqueo de nuevos duplicados en PUT, PATCH, propuestas y paleta. Se admiten asociaciones con significado distinto y se conservan relaciones heredadas para reparación. | Prueba Node de paleta aprobada; pruebas HTTP/domino pendientes |
| RF23 | Se corrigen cuantificadores (al menos un), muchos a muchos, dependencia, herencia en imperativo, retorno de método antes/después de clase, sueldo/BigDecimal, creación abreviada y órdenes compuestas independientes. | Casos de regresión añadidos; Python pendiente |
| RF22/RF28 | Chat humano persistido sin invocar IA, consulta explícita por @IA o botón, difusión WS y respaldo HTTP, saludo breve local; compatibilidad de consulta directa previa y observador proactivo. | Prueba Node de enrutamiento aprobada; pruebas de HTTP y WebSocket pendientes |

Ruff correcto; JavaScript válido y 9/9 pruebas Node. El venv sigue apuntando a un Python base inaccesible desde la sesión aislada, por lo que no se certifica la resolución de las 3 pruebas que fallaban. No se modificaron plantillas Spring/Flutter en esta ronda. Persisten validación real de Flutter, proveedores externos, pgvector, EA, navegador y seguridad de la VM. No se modificó `.env`, ni se aplicaron migraciones, commits ni remoto Git. Véase ADR-012.

## Ronda de integración de parciales: 17-12-2026

| RF | Mejora | Estado de verificación |
|---|---|---|
| RF07/RF11 | Doble clic e inspector abren edición contextual de miembros sin perder el borrador ni el historial | 3 pruebas Node, navegador pendiente |
| RF15/RF21 | Resuelta ruta equipo/?tab=qr mediante vista existente; prueba de URL | Django pendiente |
| RF30/RF31 | Reparada URL de vista previa, guardado previo, avisos de error, identificadores EA y conectores visuales, referencia del parcial | 3 pruebas Node; inspección XML histórico, pruebas Python y EA real aún pendientes |

17 pruebas Node actuales aprobadas. Ver [comparación y aceptación](09-integracion-parciales-lienzo.md). No certificar como cumplidos los flujos externos sin ejecución.

### Verificación real del editor - 17-12-2026

| RF | Evidencia observada (proyecto QA privado) |
|---|---|
| RF07/RF11 | Doble clic en clase y zona vacía, método con parámetro, arrastre de grupo, redimensión y undo con sincronización exitosa. Guardado final rev. 11. |
| RF08 | Nueva asociación desde puerto y reconexión a clase distinta, conserva identidad y total de relaciones. |
| RF15/RF21 | Pantalla de colaboradores y pestaña QR abren; URL equipo/?tab=qr resuelve. No se publicaron enlaces ni invitaciones. |
| RF19/RF20 | Presencia/tiempo real activo y corrección del falso conflicto durante ACK; concurrencia entre dos usuarios reales sigue pendiente. |
| RF30 | Vista previa XML 1.1 y enlace de descarga disponibles en navegador. Importación en EA aún pendiente. |

34 pruebas Node aprobadas, Ruff src/tests correcto. La suite pytest no pudo ejecutarse desde el usuario aislado por el Python base del venv. No se deduce certificación completa del resto del catálogo.
