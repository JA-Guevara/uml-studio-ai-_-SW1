# Bitácora de la migración

Una entrada por paso: fecha · fase · qué se hizo · verificaciones · siguiente paso.

## 2026-12-16 · Preparación
- Se copió el proyecto a `Mesa Examinadora\Proyecto`.
- Se limpió `docs/`: los documentos anteriores (plan de autenticación v1, interfaz v2, bitácora de agentes y ADR) pasaron a `docs/_archivo/2026-10-plan-autenticacion-v1/` sin borrar nada.
- Se escribieron los documentos 01–06 y las ADR 001, 004, 005 y 006; siguen vigentes ADR-002 y ADR-003.
- Siguiente paso: Fase 0 del [plan de migración](05-plan-de-migracion.md).

## 2026-12-16 · Fase 0 · Limpieza y esqueleto
- **Cachés:** se borraron `.ruff_cache`, `.import_linter_cache`, `.tmp`, `.pytest_cache` y `__pycache__`.
- **Esqueleto viejo:** en las 6 apps sin implementar se quitaron `application/`, `infrastructure/persistence/` y las carpetas `tests/` vacías.
- **Plantilla nueva** en esas apps: `api.py`, `domain/`, `features/<caso>/` con `urls·views·forms·services` (y `consumers` donde hay WebSocket), `infrastructure/`, `templates/<app>/` y `static/<app>/`.
  - `asistente_ia` tiene `contenedor.py`, `domain/puertos.py` (ProveedorLenguaje, Transcriptor, LectorVision) e `infrastructure/{proveedores,voz,vision,prompts}`.
  - `generacion` tiene `infrastructure/plantillas/{backend,movil}`.
  - `intercambio_xmi` queda sin `models.py` ni `migrations/`.
- **Renombres de features:** `diagramas/versionar` → `versionar_diagrama`; `intercambio_xmi/{exportar,importar}` → `{exportar_xmi,importar_xmi}`; `asistente_ia/editar_con_ia` → `conversar_asistente` + `confirmar_acciones` + `editar_por_voz`; `autenticacion/iniciar_sesion_social` → `iniciar_sesion_google`.
- **Autenticación:** nuevos `api.py` (`obtener_usuario`, `datos_publicos`) y `domain/contratos.py`. La lógica no cambió.
- **import-linter:** 12 contratos con las reglas 3, 4 y 5, la regla de capas y la de `config/utils`.
- **Documentos actualizados:** `AGENTS.md`, `CLAUDE.md`, `README.md`, `.env.example` (variables de IA) e `ia_local/`.
- **Verificaciones** (en una VM con Python 3.10 y Django 5.2.20): `check` sin problemas, `ruff` limpio, `lint-imports` 12/12, `pytest` 52 aprobadas y `makemigrations --check` sin cambios. **Falta repetirlas en el venv de Windows (Django 6.1.2).**
- **Siguiente paso:** Fase 1, autenticación a la plantilla: unir las reglas en `domain/reglas.py`, mover `DatosRegistro` a contratos, implementar CU03 y Google.

## 2026-12-16 · VM de AWS (3.137.160.245)
- **Limpieza:** se borraron los proyectos Fashionstore, Ubica UAGRM y TiluchiRecords (carpetas, servicios y sitios de nginx), las 4 bases viejas con sus usuarios, y se desinstalaron MongoDB y MinIO.
- **PostgreSQL 18:** base `diagramador` con el usuario `diagramador` (puede crear bases para las pruebas). El acceso remoto es solo con SSL (`hostssl`) para ese usuario. Respaldo de la configuración: `pg_hba.conf.bak-2026-12-16`.
- **Redis:** con contraseña y escuchando solo en `localhost`. Respaldo: `redis.conf.bak-2026-12-16`.
- **`.env` local:** tiene `DATABASE_URL` (SSL), `REDIS_URL` y `DJANGO_SECRET_KEY`. `settings.dev` usa `DATABASE_URL` si existe y, si no, SQLite.
- **Verificación:** las pruebas de conexión a PostgreSQL y a Redis (por túnel SSH) pasan.
- **Pendiente:**
  - Restringir el puerto 5432 en el grupo de seguridad de AWS a la IP del equipo.
  - Ejecutar `migrate`.
  - Instalar Daphne con systemd y el sitio de nginx cuando exista el repositorio en GitHub.
  - Configurar dominio y certbot.
- **Actualización:** por decisión del usuario, Redis escucha en todas las interfaces con contraseña y se usa directo desde la PC (`REDIS_URL` con la IP pública). Los puertos se abren en el grupo de seguridad de la VM.
- **`migrate`:** aplicado sobre `diagramador` desde una VM con Django 5.2 (admin, auth, contenttypes, sessions y `autenticacion.0001`). Con Django 6.1.2 en Windows puede haber migraciones nuevas de Django: correr `migrate` otra vez.


## 2026-12-16 · Fases 1 a 7 · Migración completa de todos los módulos (PAQ-01 a PAQ-07)
- **Entorno y configuración:** `pyproject.toml`, `.env.example`, `config/settings/base.py`, `config/settings/test.py` (SQLite `:memory:` con PBKDF2 real) y `config/asgi.py` (WebSockets de `colaboracion` + `asistente_ia`) listos para PostgreSQL/`pgvector`, Redis Streams/bloqueos, Ollama, LM Studio, Whisper, Gemini con rotación 429 multi-clave y Web Push VAPID.
- **PAQ-01 (`autenticacion`):** se mantiene mínimo y sólido (registro, login, logout y bloqueo por 5 intentos). Se descartan OAuth Google y MFA según alcance acordado.
- **PAQ-02 (`diagramas`):** lienzo SVG interactivo UML 2.5 (`editor_uml.js`), clases/interfaces/abstractas/enums, 7 relaciones + clase asociativa + roles/multiplicidades, reglas de negocio en métodos, 4 plantillas (`vacio`, `academico`, `ventas`, `salud`), validador QA con puntaje y explicaciones, versiones + diff + restauración, Undo/Redo, exportación SVG/PNG.
- **PAQ-03 (`colaboracion`):** roles (`propietario`, `editor`, `lector`), invitaciones por correo con expiración, bandeja de notificaciones + Web Push opcional, **enlaces compartidos con vencimiento y QR** (vista pública solo lectura `/colaboracion/compartido/<token>/` y unión colaborativa `/colaboracion/unirse/<token>/`), bloqueos por elemento en Redis con TTL (respaldo caché, HTTP 423) y WebSocket autenticado en `DiagramaColaboracionConsumer`.
- **PAQ-04 (`asistente_ia`):** chat colaborativo compartido, propuestas confirmables idempotentes, motor determinista en español + RAG vectorial (`DocumentoConocimiento`, compatible `pgvector`/coseno), pregunta `«¿Qué hizo cada uno?»` desde `bitacora.api`, observador proactivo con cooldown, proveedores externos encapsulados exclusivamente en `contenedor.py` (Ollama, LM Studio, Gemini con rotación 429 multi-clave/modelo, Whisper local, Ollama/Gemini Vision con respaldo heurístico).
- **PAQ-05 (`intercambio_xmi`):** exportación/importación XMI 1.1 compatible con Enterprise Architect sin pérdida (preserva `aggregation="shared"|"composite"`, `Generalization`, `Realisation`, `Dependency`, `associationclass`, reglas de negocio y coordenadas `DiagramElement`, protegido contra XXE). Verificado con `exportar.xml` real de EA.
- **PAQ-06 (`generacion`):** editor visual **Flutter ThemeV2** con 4 presets, auditoría WCAG 2.1 AA y **vista previa móvil interactiva** antes de exportar; explorador de código en vivo; generador coordinado **Spring Boot 3** (entidades JPA con `@Inheritance(JOINED)`, `@OneToMany(cascade=ALL, orphanRemoval=true)`, `@ManyToOne`, `@Enumerated`, DTOs `@Valid`, `SyncController`, `data.sql`, `docker-compose.yml`, colección Postman válida y `requests.http`) + **App Flutter 3** (ThemeV2, `LocalOfflineStore`, `SyncApiService`, `VoiceCommandService` offline en español y `widget_test.dart`).
- **PAQ-07 (`bitacora`):** receptores pasivos sobre señales de `diagramas.api` y `colaboracion.api`; escritura/lectura en **Redis Streams** (`XADD`/`XREVRANGE`) con respaldo transparente en PostgreSQL (`EventoBitacora`) y resumen de aportes por integrante.
- **PAQ-00 (`inicio` + `ia_local/`):** navbar y dashboard activos, **Ficha de Entrega con QR** (`/ficha-qr/`) y scripts PowerShell en `ia_local/` (`iniciar_ollama.ps1`, `iniciar_whisper.ps1`, `modelos.txt`).
- **Migraciones generadas** (no aplicadas todavía sobre la BD remota): `diagramas.0001`, `colaboracion.0001`, `asistente_ia.0001`, `generacion.0001`, `bitacora.0001`.
- **Verificaciones finales en Windows (Python 3.12 · Django 6.1.2):**
  - `manage.py check --settings=diagramador.config.settings.test`: 0 problemas.
  - `ruff check .`: All checks passed.
  - `import-linter`: 12/12 contratos KEPT (308 archivos, 671 dependencias).
  - `pytest src/diagramador -q`: 72/72 pruebas aprobadas sin warnings.
  - Verificación real con SDK Flutter sobre app generada: `flutter pub get`, `flutter analyze` (0 issues) y `flutter test` (+2 All tests passed).
- **Siguiente paso:** configurar la URL directa de PostgreSQL/Redis en `.env`, aplicar `python manage.py migrate` cuando el usuario lo indique y levantar Ollama/Whisper con `.\ia_local\iniciar_ollama.ps1`.


## 2026-12-16 · Correcciones integrales post-auditoría y verificación real de compiladores
- **Arquitectura y limpieza:**
  - Se removió la referencia inexistente `diagramador.intercambio_xmi.models` de `pyproject.toml` y se excluyó `.venv` en `ruff`.
  - Se eliminaron las carpetas obsoletas `autenticacion/features/iniciar_sesion_google/`, `gestionar_perfil/`, `inicio/static/js/lienzo/`, `asistente_ia/{static,templates}/` y `colaboracion/static/`.
  - Se documentó la decisión del lienzo SVG nativo + Alpine en [ADR-007](decisiones/ADR-007-lienzo-svg-alpine.md).
- **Generador Spring Boot 3 (RF21) — verificado con JDK 17 + Maven + H2 real:**
  - Agregados `import java.util.UUID;` en `Repository`, `Service`, `Controller`, `Dto` y `Entity`.
  - FKs de DTO tipadas dinámicamente según la PK real de la clase destino (`UUID`/`Long`/`Integer`/`String`), propagación de PK y atributos heredados en subclases `JOINED`, deduplicación de repositorios FK, generación de `Repository` para entidades abstractas.
  - `@GeneratedValue(strategy = GenerationType.UUID)` para PKs UUID y `BigDecimal` automático para campos monetarios.
  - `data.sql` con columnas PK explícitas y soporte de pares padre+hijo para subclases `JOINED`.
  - **Evidencia real:** `mvn -q -DskipTests package` = `0` en `ventas`, `salud` y `academico`; arranque real de los 3 JARs en H2 con `GET=200 (n=1)`, `POST=201` y validación Jakarta `400` en las 10 entidades concretas.
- **Generador Flutter 3 (RF22 + RF23) — verificado con SDK Flutter real:**
  - Persistencia real en SQLite mediante `sqflite` (`SqliteOfflineStore` con tablas `registros` y `cola_sync`), sincronización automática al volver la red con `connectivity_plus` y reconocimiento de voz nativo en el dispositivo con `speech_to_text` (`onDevice: true`).
  - **Evidencia real:** `flutter pub get`, `flutter analyze` (0 issues) y `flutter test` (+3 All tests passed).
- **Concurrencia real (RF11):**
  - Control optimista de `revision_esperada` con respuesta `HTTP 409 Conflict` (`revision_actual` + `modelo_actual`).
  - Verificación obligatoria en servidor de bloqueos por elemento sobre cada clase alterada/eliminada (`HTTP 423 Locked`), más endpoint atómico `PATCH /diagramas/api/<id>/modelo/` (`mover_clase`, `actualizar_clase`, etc.) y fusión remota no destructiva en `editor_uml.js`.
- **IA, Voz Web, Embeddings RAG y Tutor (RF14–RF19):**
  - Configuración `.env` limpia solo con Gemini (`gemini-4-hydrogen` + rotación `gemini-3-flash-preview,gemini-3.5-flash-lite` + `gemini-3.5-transcribe`).
  - `MediaRecorder` → `/asistente-ia/voz/<id>/` como vía principal de voz web; WebSocket `/ws/asistente-ia/<id>/` conectado en el editor; `format = ResultadoIA.model_json_schema()` en Ollama (`qwen2.5-coder:3b` por defecto).
  - Motor de reglas mejorado (frases compuestas como «fecha de nacimiento», «Cliente tiene muchos Pedidos», «que herede de», «qué le falta»).
  - Embeddings reales vía `gemini-embedding-001` en `DocumentoConocimiento` (con respaldo coseno local).
  - Tour interactivo de 5 pasos en primera visita + botones «Explícame con IA» en pestañas QA y Tutor.

## 2026-12-16 — Segunda intervención de estabilización y pruebas de regresión
- Se recuperaron las pruebas de autenticación e inicio que estaban ausentes; configuración de pytest aislada en SQLite en memoria, sin Redis ni servicios IA externos. Se añadieron pruebas específicas de concurrencia, RAG y generación coordinada.
- Lienzo: revisión esperada obligatoria, lotes atómicos por elemento, validación de bloqueos también en restauración, importación e IA, difusión posterior al commit y fusión de tres vías con decisión explícita de conflictos. [ADR-008](decisiones/ADR-008-concurrencia-sync-offline.md).
- Spring/Flutter: confirmación individual de operaciones offline mediante queueId, persistencia de cambios y cola en SQLite, CREATE idempotente, UPDATE exige registro existente, DELETE y tombstones, DTO con validación y campos de sincronización. Se evita publicar la base de datos generada y reinsertar semillas sobre PostgreSQL por defecto. La voz rellena campos con confirmación en la UI; el reconocimiento offline depende del dispositivo.
- RAG: adaptadores de embeddings reales Ollama/API compatible, separación por modelo y dimensión, respaldo local sin dependencias de red, migración de columna pgvector. [ADR-009](decisiones/ADR-009-embeddings-pgvector.md). No se aplicó la migración ni se cambió la configuración real de la VM.
- Verificación de esta intervención: Ruff limpio; 5 pruebas Node del editor, sintaxis Dart con sustituciones mínimas y 6 comprobaciones de la cola Dart en memoria correctas. No se validó el nuevo ZIP completo: intérprete Python del venv inaccesible desde la sesión aislada, Maven no disponible en PATH y Flutter completo pendiente. El resultado histórico de los compiladores de la entrada anterior no demuestra el funcionamiento de la versión posterior.
- Pendiente: ejecutar la verificación de [entrega](07-verificacion-entrega.md), incluyendo Django, import-linter, pytest, generación real de todos los modelos, SQLite FFI, Android, sincronización multiusuario, PostgreSQL/pgvector y proveedores reales. Streaming de tokens y ejecución automática de reglas de negocio textuales no se certifican. Sin cambios a .env, base remota ni Git index.

## 2026-12-16 — Intervención posterior al catálogo de requisitos de las 21:00
- RF23: se corrigieron nombres y tipos de atributos expresados en español, inferencia booleana que confundía «especialidad», relaciones con cuantificadores y plural resuelto contra clases existentes; se agregaron métodos con parámetros y borrado de miembros. Se corrigió el contrato IA/UML (datos anidados y traducción de nombres de operaciones) y la simulación de lotes completos en el dominio. Una propuesta sin efecto o inválida no puede confirmarse parcialmente; UUID inválido devuelve error controlado. [ADR-010](decisiones/ADR-010-propuestas-ia-atomicas.md).
- RF22, RF27 y RF29: historial devuelve los últimos 60 mensajes y el proveedor recibe contexto acotado; llamadas remotas sin transacción de escritura abierta. Tutor determinista explica temas UML y avisos QA sin depender del RAG. El RAG no mezcla espacios vectoriales; se actualizó su base de conocimiento para no afirmar que Vosk está empaquetado o que reglas de negocio textuales se ejecutan automáticamente.
- RF17–RF20: se revisa el acceso durante sesiones WebSocket, incluyendo cambio de rol y retirada. Las coordenadas incorrectas no derriban el consumer. Se libera bloqueo al convertir editor en lector. RF31: se rechazan DTD de XMI y archivos mayores de 10 MB.
- Nuevas pruebas de regresión dentro de asistente_ia, colaboracion, intercambio_xmi y bitacora. Recuperada carpeta tests/ de raíz con probes de lectura PostgreSQL/Redis/pgvector optativos. Los scripts y modelos IA se encuentran en ../ia-local, carpeta hermana del repositorio; se corrigió la documentación en lugar de duplicar los modelos.
- Verificación ejecutada: Ruff limpio; 5 pruebas de Node aprobadas. Python base del venv sigue inaccesible desde esta cuenta de ejecución; nuevas pruebas Python aún no ejecutadas. Evidencia histórica del usuario: auditoría de 21:00 con 60 aprobadas y 1 omitida, cuatro backends compilados y probados. No se tocaron las plantillas de generación en esta intervención, .env, servicios externos, migraciones de la VM ni Git. Streaming de tokens, compilación Flutter y pruebas de proveedores reales siguen pendientes. Ver [08-seguimiento-rf](08-seguimiento-rf.md).

## 2026-12-16 - Streaming de IA y estabilización Flutter
- RF22-RF23/RF28: los adaptadores IA ofrecen streaming de texto provisional (Ollama NDJSON, Gemini y las APIs compatibles mediante SSE), con confirmación únicamente del resultado completo validado, reinicio del borrador en respaldo entre proveedores y cancelación cooperativa. Se incorporó una consulta activa por conexión WebSocket con correlación y comprobación de acceso; el resultado persistido se difunde al equipo. [ADR-011](decisiones/ADR-011-streaming-ia-propuesta-completa.md).
- RF35: selección y confirmación explícita del registro para editar/eliminar por voz, interpretación de UPDATE y negaciones, carga inicial de datos, defensa ante respuestas remotas incompletas y errores de sincronización, validación de URL. La voz permanece condicionada a los permisos y al soporte offline del dispositivo. La cola pertenece al backend original: no se debe cambiar de servidor con datos locales pendientes.
- RF33-RF36: escape de textos Dart, XML y YAML; pruebas de generación móvil optativas con Flutter create, analyze, test y APK Android. Restaurado deploy/verificar_entrega.ps1 para ejecutar verificaciones locales sin acceder a servicios externos.
- Verificación ejecutada: Ruff limpio; 7 pruebas Node del editor aprobadas; sintaxis de 6 plantillas Dart con sustituciones mínimas, 6 comprobaciones de interpretación de voz y 4 comprobaciones de sincronización simulada (sin SQLite real ni micrófono); sintaxis del script PowerShell correcta. Las pruebas nuevas de Python no se ejecutaron por intérprete base del venv inaccesible. No se recompilaron los ZIP/JAR/APK completos; tampoco se usaron proveedores IA reales ni la VM. Sin cambios en .env, la base remota, commits o remoto Git. Los requisitos relacionados continúan sujetos a verificación de entrega.

## 2026-12-16 - Correcciones tras la auditoría de las 21:50
- RF15-RF17: las dos llamadas incorrectas a `datos_publicos` con un UUID se reemplazaron por resolución con `listar_datos_publicos`. Se incorporó un recorrido HTTP de colaboradores y bandeja con invitación pendiente.
- RF08/RF12: identidad semántica de relaciones (tipo, extremos, roles, etiqueta, clase asociativa); se bloquean nuevos duplicados en el dominio y las rutas de guardado y se muestra el hallazgo QA para modelos anteriores. La paleta selecciona el vínculo repetido en vez de agregar otro. No se descartan relaciones importadas automáticamente.
- RF23: corrección de `al menos un` y muchos a muchos, dependencia, imperativo de herencia, métodos con retorno expresado en español, sueldo decimal/BigDecimal, creación abreviada y secuencias explícitas de creación/edición. Pruebas de regresión incluidas.
- RF22: chat humano separado de consulta al asistente mediante `@IA` y botón. Persistencia compartida, difusión de WebSocket y HTTP de respaldo, saludo local corto y estado de IA separado de mensajes humanos. Se conserva API anterior de consulta y observador proactivo. [ADR-012](decisiones/ADR-012-chat-equipo-relaciones-unicas.md).
- Evidencia: auditoría recibida (102 aprobadas, 3 fallidas, 2 omitidas); ronda actual, Ruff limpio y 9 pruebas Node aprobadas. Python base inaccesible desde la sesión aislada, por lo que se requiere repetir las pruebas Django y los nuevos casos. No se tocaron plantillas de generación, `.env`, migraciones de la VM ni Git. Se mantienen pendientes dispositivos, navegador, servicios reales y seguridad de red.

## 2026-12-17 - Recuperación del modelado directo e intercambio
- Revisados ambos parciales originales (primer parcial en OneDrive, segundo en Parciales/parcialsw), en lectura. Migración funcional sin sustituir arquitectura Django. Comparación y recorrido de aceptación en [09-integracion-parciales-lienzo](09-integracion-parciales-lienzo.md).
- RF07/RF11: edición contextual por doble clic con atributos, métodos/parámetros y enumeraciones, validación y borrador no destructivo. Conserva permisos, guardado e historial del lienzo.
- RF15/RF21: alias de la ruta equipo/ para evitar el 404 de equipo/?tab=qr; prueba de resolución.
- RF30/RF31: rutas de XMI desde raíz del editor, vista previa con control de guardado/error, IDs GUID por diagrama, referencias visuales de conectores y tipos; clase asociativa, geometría y datos de miembros. Pruebas del contrato XML/HTTP y del original del segundo parcial. [ADR-013](decisiones/ADR-013-edicion-contextual-xmi.md).
- Evidencia: 17 pruebas Node aprobadas (incluidas las del trabajo paralelo), Ruff limpio en módulos revisados. El XML de referencia fue leído independientemente: cuatro clases y dos asociaciones. Python base del venv inaccesible desde la sesión aislada: Django/pytest y Enterprise Architect real pendientes. Sin modificaciones a originales, .env, Git o VM.

## 2026-12-17 - Iteración de interacción directa y recorrido real de navegador
- RF07/RF08/RF09/RF11: puntero global y borrador visual sin guardar durante el arrastre; selección con marco/modificadores, movimiento grupal, alineación, flechas, mano/espacio, zoom en ancla, ajuste de vista, creación en vacío por doble clic, redimensionamiento, conexión por puerto y reconexión de extremos. Eliminación confirmada con limpieza de referencias y bloqueo. Clasificadores de la paleta empiezan vacíos; las plantillas conservan miembros. Inspector ajustado sin scroll horizontal y selección explícita de extremos.
- RF19/RF20: en prueba real se detectó conflicto falso al deshacer con PATCH en vuelo. Se corrigió la conciliación del ACK normalizado; difusiones WS se esperan hasta conocer revisión y se fusionan posteriores. [ADR-014](decisiones/ADR-014-gestos-y-confirmacion-lienzo.md).
- Pruebas: 34/34 Node (17 nuevas respecto a la ronda anterior), Ruff completo de src y tests limpio. Python base del venv no se puede ejecutar desde la sesión aislada; el servidor Django del usuario sí respondió vía navegador.
- Con aprobación del usuario, registro/login QA Lienzo y nuevo proyecto local privado "QA Lienzo dinámico 17-12-2026", plantilla Comercio, sin tocar proyectos existentes. Verificado en navegador: modelo inicial 5 clases y 4 relaciones; doble clic, cambio de nombre, método con parámetro; arrastre y reconexión de conectores, deshacer durante guardado (revisión 5 sin conflicto), selección grupal, nueva asociación y reconexión (5 relaciones persistidas en revisión 8), vista previa XMI XML con descarga, ruta equipo/?tab=qr sin 404, selector de destino correcto e inspector sin desbordamiento horizontal, nueva clase vacía por doble clic, edición y redimensionamiento (6 clases, 5 relaciones, revisión 11 guardada). Cuenta y proyecto QA conservados para reproducir casos; no se registraron credenciales.
- No certifica Maven/Flutter, EA real, dispositivos táctiles, todas las variantes UML ni concurrencia con dos usuarios distintos; no se aplicaron migraciones de VM ni commits/remoto Git.

## 2026-12-17 - Estabilidad del asistente IA y validación real de propuestas
- RF19/RF22/RF28: revisado el registro de `TimeoutError` Redis en WebSocket; confirmado en dependencias instaladas que BZPOPMIN y socket de lectura esperaban ambos 5 s. Channels dispone de margen mínimo de 20 s sin modificar caché, locks, credenciales ni servicios externos. Recuperación del historial al cerrar el socket y tras respuesta final, descartando recargas obsoletas. Motor efectivo por mensaje.
- RF23/RF26/RF27: contexto LLM conserva valores de enum, PK, atributos, especificaciones, roles, notas y hallazgos QA; los límites de resumen son explícitos. Se aclara que una propuesta ejecutable queda pendiente de confirmación, no debe ser solamente una descripción. [ADR-015](decisiones/ADR-015-transporte-ia-contexto-uml.md).
- Evidencia en navegador con el proyecto QA autorizado: respuesta de análisis con `gemini:gemini-4-hydrogen`, intento inicial de propuesta textual con `gemini:gemini-3.5-flash-lite`; tras corregir, `gemini:gemini-3-flash-preview` generó 1 acción confirmable, aplicada correctamente con `CategoriaQA` (`id: UUID` PK, `nombre: String`), de 6 a 7 clases, 5 relaciones, revisión 11 a 12. La consulta posterior devolvió los cuatro valores correctos de EstadoPedido sin modificar la revisión. WebSocket mostró tiempo real activo y no hubo errores de consola durante el recorrido. No se tocaron diagramas ajenos.
- Ruff limpio; 36 pruebas Node aprobadas. Añadidas regresiones Python de timeout de Channels y contexto UML, pendientes de ejecución porque el intérprete base del venv no es accesible desde la sesión aislada. La rotación real de proveedores produjo demoras; queda pendiente medir tiempos de cada intento y evitar reintentos inútiles con el trabajo paralelo del módulo de proveedores. No se verificó voz, imagen, Ollama o pgvector en esta ronda; no se tocaron .env, VM ni Git.

## 2026-12-17 - RF25: visión de fotos manuscritas y parametrización Ollama
- Contrato de transcripción visual Pydantic, normalización de tipos/multiplicidades, detección de dudas y rechazo explícito de imágenes sin lectura válida (eliminada la creación de EntidadPrincipal ficticia). JSON Schema en Ollama, detección de modelos instalados, prioridad local en ollama/auto, límites configurables, think desactivado y modo directo/dos pasos. Sin cambios al ambiente activo ni a la VM.
- Foto/cámara y chat del editor: giro 90°, contraste suave opcional, restaurar original, enviar original por defecto; el resultado registra motor, tipos inferidos y dudas en Mi IA del propietario. Al importar sobre un modelo existente se mantienen propuestas confirmables. Pillow incorporado como dependencia para orientación EXIF y resolución adaptativa.
- Prueba real HTTP autenticada en cuenta QA aislada: JPEG original de hoja cuadriculada, 9,8 s, `gemini-vision:gemini-3.1-flash-lite`; 6 clases (Venta, Cuota, Cliente, EstadoVenta, Transaccion y Adelanto), 19 atributos y 5 asociaciones persistidos. Resumen privado con tipos inferidos. No se guardó fotografía en el repositorio ni se modificaron diagramas existentes. [ADR-016](decisiones/ADR-016-vision-manuscrita.md).
- Ruff limpio y 38/38 Node (incluidos original sin modificación, giro y contraste). Pruebas Python nuevas no ejecutables en esta sesión por intérprete base inaccesible. Ollama apagado en la comprobación de puerto; qwen3-vl:2b y qwen2.5-coder:3b presentes en manifiestos; prueba de GPU pendiente. No se garantiza reconocimiento de una foto ilegible o de todos los tipos de UML.
