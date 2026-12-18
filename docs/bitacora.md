# Bitácora

Una entrada por sesión de trabajo: fecha · qué se hizo · verificación · siguiente paso.
El historial de la migración (16 y 17 de diciembre) está en `_archivo/2026-12-migracion/bitacora.md`.

## 2026-12-17 · App movil (PAQ-08): API REST v1 con Bearer Token SHA-256, Swagger y WebSocket móvil
- **Nueva app `src/diagramador/movil/` (`django-ninja 1.8.0`):** capa superior al mismo nivel de `inicio` (sin dependencias inversas), con `domain/` puro (reglas de token SHA-256, vencimiento `TOKEN_MOVIL_DIAS=30`, filtro incremental `?desde=` y contratos Pydantic), modelo `TokenMovil` (`migrations/0001_initial.py`), autenticación `HttpBearer` y documentación OpenAPI/Swagger en `/api/movil/v1/docs`.
- **Endpoints `/api/movil/v1/`:** `POST /login` (reutiliza bloqueo por 5 intentos), `POST /logout`, `GET /me`, `GET /diagramas?desde=`, `GET /diagramas/{id}` (con SVG + puntaje QA + rol), `GET /diagramas/{id}/versiones?desde=`, `GET /diagramas/{id}/actividad?desde=`, `GET/POST /diagramas/{id}/chat` (grupal `@IA` y privado) + `POST /diagramas/{id}/chat/confirmar`, `GET /notificaciones?desde=`, `POST /notificaciones/{id}/leer` y `POST /invitaciones/{id}/responder`.
- **WebSockets en tiempo real para móvil (`config/asgi.py`, `movil/infrastructure/ws_middleware.py`):** `TokenOOrigenWebSocketMiddleware` autentica clientes nativos con `Authorization: Bearer` sin exigir `Origin` y mantiene `AllowedHostsOriginValidator(AuthMiddlewareStack(...))` intacto para la web.
- **Ampliación delgada de `api.py` y contratos:** `autenticacion` (`verificar_credenciales`), `diagramas` (`listar_versiones`), `colaboracion` (`listar_bandeja_usuario`, `marcar_notificacion_leida`, `responder_invitacion`) y `asistente_ia` (`listar_chat`, `enviar_mensaje_chat`, `confirmar_solicitud_ia`); **14/14 contratos** `import-linter` en `pyproject.toml`.
- **Verificación:** migración `movil` aplicada, `check`, `makemigrations --check`, `ruff` (limpio), `lint-imports` (**14/14**), Node (**41/41**) y `pytest` (**161 aprobadas**, 0 fallas, 0 warnings).

## 2026-12-17 · Limpieza de .env.example, ajuste Ollama RTX 3050 Ti y benchmark real híbrido
- **Configuración limpia (`.env.example`, `config/settings/base.py`, `ollama.py`):** `.env.example` reducido a las 13 variables esenciales (sin relleno de perillas internas); `IA_PROVEEDOR` vacío ahora cae al valor por defecto con `or`; `ProveedorOllama` filtra `candidatos` contra `/api/tags` para no intentar modelos no instalados (`HTTP 404`); `OLLAMA_VISION_MAX_PX` ajustado a `768`.
- **Benchmark real en RTX 3050 Ti (4 GB VRAM):** `qwen2.5-coder:3b` local respondió en **3,28 s** (acción simple) y **3,58 s** (multi-acción con KV-Cache, 2,16 GB VRAM); Gemini `3.1/3.5-flash-lite` respondió en **1,99–8,84 s** (con rotación automática ante `503`) y Visión Gemini leyó la foto manuscrita de 6 clases + 5 relaciones en **4,93 s** (`qwen3-vl:2b` local terminó en 32,5 s sin timeout pero sin JSON válido para manuscrito denso).
- **Verificación:** `155/155` `pytest`, `41/41` Node, `ruff` limpio, `manage.py check` en 0 y **13/13 contratos** (`import-linter`).

## 2026-12-17 · Nombres por título, puente IA opcional en Spring Boot (Ollama/Gemini) e intérprete offline fluido en Flutter
- **Nombres derivados del título del diagrama (`generacion/domain/plan_generacion.py`, plantillas backend y móvil):** `nombre_artefacto`, `paquete_java`, `nombre_paquete_flutter` y BD por defecto nacen del título normalizado (p. ej. *«Tienda Electrodomésticos»* → `tienda-electrodomesticos-1.0.0.jar`, `com.diagramador.tienda_electrodomesticos`, `tienda_electrodomesticos`), evitando palabras reservadas Java/Dart.
- **Puente IA opcional en Spring Boot (`AsistenteController.java.j2`, `renderizador.py`, `.env.example.j2`, `README.md.j2`):** expone `GET /api/asistente/estado` y `POST /api/asistente/interpretar` consultando **Ollama local** (`OLLAMA_URL`, `OLLAMA_MODELO=qwen2.5-coder:3b`) y respaldo opcional OpenAI-compatible/Gemini en `.env`; valida acciones/campos contra el catálogo UML y degrada limpiamente (`disponible: false`) si Ollama está apagado.
- **Flutter local-primero + respaldo IA (`voice_command_service.dart.j2`, `sync_service.dart.j2`, `home_screen.dart.j2`, `widget_test.dart.j2`):** el intérprete offline del teléfono corre primero (0 ms) y ahora entiende frases sin comas (*«crear producto refrigerador precio 4500»*); solo consulta `/api/asistente/interpretar` cuando la frase es ambigua y siempre pide confirmación en el formulario.
- **Verificación real integral:** `tienda-electrodomesticos-1.0.0.jar` compilado y probado en vivo con Ollama simulado (encendido → propuesta validada; apagado → `disponible: false` en 1,09 s), `flutter pub get` + `flutter analyze` (**0 errores**) + `flutter test` (**9/9**), `pytest` (**155/155**), Node (**41/41**), `ruff` limpio y **13/13 contratos** (`import-linter`).

## 2026-12-17 · URLs directas DATABASE_URL/REDIS_URL en Spring Boot, selector FK y arranque 1-paso offline en Flutter
- **Backend Spring Boot generado (`Application.java.j2`, `.env.example.j2`, `ejecutar.ps1.j2`, `README.md.j2`):** traductor nativo Java `aplicarUrlsDeEntorno()` que acepta directamente `DATABASE_URL=postgresql://...` y `REDIS_URL=redis://...` en `.env` o producción (`java -jar`); parámetro `-Offline` (`mvn -o`) para arrancar 100 % sin internet contra PostgreSQL local.
- **App Flutter generada (`home_screen.dart.j2`, `.env.example.j2`, `ejecutar.ps1.j2`, `README.md.j2`, `renderizador.py`):** selector desplegable (`DropdownButtonFormField`) para claves foráneas (`ManyToOne`/`OneToOne`) mostrando nombres legibles en lugar de UUIDs manuales; `.env.example` (`API_BASE_URL`) y `ejecutar.ps1` con `adb reverse` automático para cable USB, `-Offline` y `-BuildApk`.
- **Verificación real «Tienda de Electrodomésticos» (5 tablas: `Categoria`, `Marca`, `Electrodomestico`, `Cliente`, `Venta`):** Maven `package` (`rc=0`), CRUD real con claves foráneas y `POST /api/sync` (`SINCRONIZADO`), más `flutter pub get`, `flutter analyze` (**0 errores/advertencias**) y `flutter test` en verde; monolito `155/155` `pytest`, `41/41` Node y `13/13` contratos.

## 2026-12-17 · Compilación real de App Flutter (APK Android) y corrección de mensaje IA
- **Rechazo claro en asistente IA (`asistente_ia/features/conversar_asistente/services.py`, `test_flujo_ia.py`):** cuando el validador descarta una acción (p. ej. relación o clase duplicada), se reemplaza el texto previo que prometía «pulsa Confirmar» por el motivo real del rechazo (`No puedo aplicar la propuesta: ...`).
- **Compilación real del ZIP Flutter (`Flutter 3.47.5` · `Dart 3.13.4`):** extraído el ZIP generado de la plantilla Ventas (y verificado también en Salud), ejecutados `flutter create --platforms=android --project-name app_uml_generada .` (conservando `RECORD_AUDIO` en `AndroidManifest.xml`), `flutter pub get`, `flutter analyze` (**0 errores/advertencias**), `flutter test` (**8/8 aprobadas**: ThemeV2, SQLite persistente, cola de sincronización y comandos de voz offline en español) y `flutter build apk --debug` (**`app-debug.apk` compilado sin errores**).
- **Verificación del monolito:** `check`, `ruff` (limpio), `lint-imports` (**13/13**), Node (**41/41**) y `pytest` (**155 aprobadas**, 0 fallas).

## 2026-12-17 · Administración de plataforma, buscador al invitar, contexto IA persistente y ZIP listo para ejecutar
- **Limpieza de interfaz (`edicion_directa.js`, `edicion_directa.html`, `lienzo.html`, `navbar.html`, `menu_usuario.html`, `plan_generacion.py`):** atributos en Propiedades muestran por defecto `Visibilidad · Nombre · Tipo · PK` ocultando `Static` y `Oblig.` bajo el botón opcional `Opciones UML (Static / Oblig.)`; `requerido` se enlaza con `nullable = false` en Spring Boot; botón `Imán` reemplazado por ícono SVG de cuadrícula; `Ficha QR` reubicada en el menú de usuario (`Ficha de entrega (QR / PDF)`).
- **Contexto IA persistente por diagrama y KV-Cache para Ollama (`rag.py`, `_base.py`, `ollama.py`, `conversar_asistente/services.py`, `settings/base.py`):** resumen compacto UML persistido en `DocumentoConocimiento` y cacheado por `(diagrama_id, revision)` (~70 % menos tokens), historial multi-turno nativo con `system` estable y parámetros seguros para 4 GB VRAM (`OLLAMA_NUM_CTX=4096`, `OLLAMA_NUM_PREDICT=1200`, `OLLAMA_KEEP_ALIVE=10m`, `repeat_penalty=1.05`).
- **Buscador de usuarios al invitar (sin SMTP) y Panel de Administración (`/administracion/`):** autocompletado en vivo por nombre/correo (`GET /autenticacion/usuarios/buscar/`) integrado en «Nuevo proyecto» y `Acceso / QR`; nuevo panel exclusivo para administradores (`inicio/features/administrar_plataforma/` + `autenticacion/features/gestionar_usuarios/`) para crear cuentas sin SMTP, gestionar roles globales (`Administrador` / `Usuario estándar`), activar/desactivar cuentas y auditar salud de PostgreSQL, Redis e IA.
- **ZIP exportado listo para descomprimir y ejecutar (`backend/.env.example.j2`, `ejecutar.ps1.j2`, `ejecutar.sh.j2`, `docker-compose.yml.j2`, `application.yml.j2`):** incluye `.env.example` para PostgreSQL y Redis, `redis:7-alpine` en Docker Compose y `ejecutar.ps1` con descarga automática de Maven portable 3.9.9 si no está en `PATH`.
- **Verificación:** `check`, `makemigrations --check`, `ruff` (limpio), `lint-imports` (**13/13**), Node (**41/41**), `pytest` (**154 aprobadas**, incluyendo colaboración simultánea de 3 usuarios en Channels), compilación real del ZIP extraído con Maven + Java 17 (`mvn package rc=0`, `GET /api/clientes` 200, OpenAPI 200, `POST /api/clientes` 201) y recorrido E2E multiusuario en navegador real (`Administrador` + `Carlos QA`, 0 errores JS/HTTP).

## 2026-12-17 · Edición inline estilo StarUML, catálogo de tipos UML y cursor Flecha/Mano
- **Edición inline sobre tarjetas (`editor_uml.js`, `lienzo.html`, `lienzo.css`):** doble clic directo en nombre, atributos, métodos o valores enum y botones `+` por compartimento para editar/agregar con sintaxis UML (`- campo: dec PK`, `+ metodo(x: double): bool`) sin abrir modal.
- **Tipos de datos y validación en Propiedades (`edicion_directa.js`, `edicion_directa.html`, `modelo_uml.py`, `reglas.py`):** selector de visibilidad legible (`- Privado`, `+ Público`, `# Protegido`, `~ Paquete`), selector categorizado de tipos UML/Java/BD + clases del diagrama + genéricos (`List<T>`, `Set<T>`, `Map<K, V>`), mensajes de error específicos por campo y botón «Corregir nombres automáticamente» para nombres manuscritos con espacios/tildes.
- **Desplazamiento y barra superior:** conmutador segmentado Flecha (`V`) / Mano (`H`, `Espacio` o clic derecho arrastrando) en la barra flotante e iconos SVG vectoriales en Deshacer/Rehacer con `user-select: none`.
- **Verificación:** `check`, `makemigrations --check`, `ruff` (limpio), `lint-imports` (**13/13**), `pytest` (**150 aprobadas**), Node (**41/41**) y prueba en navegador real (0 errores JS/HTTP).

## 2026-12-17 · Disposición fiel a la foto, botón Ordenar topológico y botones de la barra
- **Visión manuscrita con posición relativa:** `ClaseFoto` (`asistente_ia/domain/vision_uml.py`) acepta `pos_x`/`pos_y` opcionales (0–100) y `organizar_posiciones_modelo(..., preservar_posicion_relativa=True)` conserva el mapa espacial del dibujo original sin solapamientos; Ollama refuerza `repeat_penalty=1.05` y reintento seguro ante pausas.
- **Botón Ordenar y conectores ortogonales:** `autoOrdenar()` en `editor_uml.js` reemplaza la grilla alfabética por disposición jerárquica topológica (BFS por grado/herencia + baricentro por nivel), `geomRel()` distribuye puertos por borde y rodea cajas obstáculo sin atravesarlas, y `renderizarCapaSvg()` ancla las multiplicidades fuera de las tarjetas.
- **Barra del lienzo:** `.ide-barra` pasa a `overflow: visible` (evita recortar `Exportar ▾`), `● IA` y los avatares de presencia pasan a menús desplegables funcionales, `100%` restablece zoom y `↶`/`↷` distinguen claramente su estado deshabilitado.
- **Contrato ADR-017 en pruebas:** `diagramas/tests/test_concurrencia.py` usa el endpoint público `intercambio_xmi:exportar` en lugar de importar `intercambio_xmi.api`.
- **Verificación:** `check`, `makemigrations --check`, `ruff` (limpio), `lint-imports` (**13/13**), `pytest` (**150 aprobadas**, 5 omitidas), Node (**39/39**) y prueba en navegador real con foto manuscrita de ventas (6 clases, 5 relaciones, 0 cruces, 0 solapes, 0 errores JS/HTTP).

## 2026-12-17 · Orden de la estructura y documentación nueva
- **Respaldo:** commit `1d6a7d8` con el estado previo.
- **Ciclos entre apps eliminados:** `diagramas` ya no importa `colaboracion`, `asistente_ia` ni `intercambio_xmi`.
  - Los recibe por puertos (`diagramas/domain/puertos.py`) registrados en `AppConfig.ready()` y guardados en `diagramas/contenedor.py`.
  - Nuevo contrato `layers` en import-linter (13 contratos). Ver ADR-017.
- **Autenticación en la plantilla:**
  - `domain/reglas.py` une las reglas de registro y de acceso.
  - `DatosRegistro` pasa a `domain/contratos.py`.
  - Se borraron los marcadores de Google (`identidad_google.py`, `cuenta_externa.py`).
- **`api.py` delgados:**
  - `colaboracion.enviar_invitaciones_iniciales` y `crear_enlace_inicial` delegan en sus casos de uso; se quitó la lógica duplicada.
  - Las lecturas de `bitacora` pasan a `infrastructure/consultas.py`.
- **Asistente IA en su app:** el panel (`asistente_ia/templates/asistente_ia/panel_asistente.html`) y su estado JS (`asistente_ia/static/asistente_ia/js/asistente_editor.js`) salieron de `diagramas`. El editor bajó de 2 404 a 1 836 líneas.
- **Orden menor:**
  - QR único en `config/utils/qr.py` (estaba duplicado y `inicio` importaba `segno` directo).
  - Modelos de `colaboracion` en un archivo por modelo.
  - Prueba de canales de `config/` movida a `tests/`.
  - Se quitó el `urls.py` vacío de `editar_tiempo_real`.
- **Limpieza:** cachés y `staticfiles/` generados borrados; `.env.example` con las variables de IA local. La IA local sigue en la carpeta hermana `..\ia-local` (no dentro del repositorio).
- **Documentación:**
  - `docs/01`–`09`, `docs/AGENTS.md` y la bitácora anterior pasan a `_archivo/2026-12-migracion/`.
  - Nuevo documento único: `DOCUMENTACION.md`.
- **Verificación** (Python 3.12, Django 6.1.4):
  - `check`, `makemigrations --check`, `ruff` y `lint-imports` (13/13) en verde.
  - `pytest`: 149 aprobadas.
  - Node: 38/38.
  - Backend generado: compila con Maven y pasa CRUD y `/api/sync`.
  - Recorrido funcional: 68/68.
  - Navegador real: el lienzo y el asistente funcionan sin errores de JavaScript.
- **Siguiente paso:**
  - Subir el repositorio a GitHub privado.
  - Pruebas reales: Flutter en un celular, proveedores de IA y Enterprise Architect.

## 17-12-2026 · PAQ-08 API móvil (`/api/movil/v1/`) e Intercambio XMI 1.1 / 2.1 editable para Enterprise Architect
- **API móvil (`movil`, PAQ-08):** se incorporó `django-ninja` bajo `src/diagramador/movil/` con `TokenMovil` (SHA-256), middleware WebSocket por Bearer token (`config/asgi.py`), Swagger en `/api/movil/v1/docs` y contrato 14 de `import-linter` (`movil` solo consume `api.py` de otras apps).
- **Intercambio Enterprise Architect (`intercambio_xmi`, PAQ-05):**
  - **XMI 1.1 nativo EA (`xml_lxml.py`) validado con `UML_EA.DTD` (0 errores):** corregida orientación y `subtype="Strong"|"Weak"` en composición/agregación, clase asociativa con `ea_ntype="17"` y `subtype="Class"`, propiedades visuales `<UML:Diagram>` (`type="Logical"`, `EAStyle`, `DUID`, `SOID`/`EOID`, etiquetas `lb`/`rb`/`lt`/`rt`/`mt`), estereotipos `UML:ModelElement.stereotype` (`enumeration`, `realize`), literales enum con `IsLiteral=1`, enlaces `NoteLink` nativos y descarga con BOM UTF-8.
  - **XMI 2.1 / UML 2.5 con `<xmi:Extension>` (`xmi_21.py`):** exportación e importación automática (junto a XMI 1.1), incluyendo resolución de `memberEnd` en `ownedAttribute`, prefijos `EAJava_*` y eje Y negativo de EA 15/16.
  - **UI:** menú «Exportar» y modal de vista previa con pestañas `XMI 1.1 (EA · Recomendado)`, `XMI 2.1 (UML 2.5 · EA 15+)` y `JSON UML 2.5`, límite unificado a 10 MB y guía rápida de importación/exportación en Enterprise Architect.
- **Verificación:**
  - `check`, `makemigrations --check`, `ruff` y `lint-imports` (**14/14 contratos**) en verde.
  - `pytest`: **165 aprobadas**, 5 omitidas (0 fallas, 0 advertencias), incluyendo validación contra `UML_EA.DTD` oficial y round-trip XMI 1.1 / XMI 2.1.
  - Node: **42/42** aprobadas.
  - Archivos de prueba ida y vuelta generados en `..\pruebas_ea\` (`tienda_electrodomesticos_ea11.xmi` y `tienda_electrodomesticos_ea21.xmi`).

## 17-12-2026 · Invitaciones SMTP/token, campanita en tiempo real y cursores/resaltadores por color
- **Invitaciones y correo (`colaboracion`):**
  - Soporte SMTP opcional compatible con Django 6.1 `MAILERS` (`correo.py`, `base.py`, `.env.example`) sin exigir SMTP en local.
  - Ruta directa por token `/colaboracion/invitaciones/token/<token>/` (`invitacion_token.html`) utilizable con o sin cuenta previa, botón «Copiar enlace» e indicador «En su campanita» / «Sin cuenta aún» en `colaboradores.html`.
- **Campanita en tiempo real:** WebSocket personal `/ws/notificaciones/` (`NotificacionesUsuarioConsumer`), refresco inmediato + toast en `navegacion.js` y marcado de lectura vía AJAX al abrir un aviso.
- **N colaboradores en vivo (`editor_uml.js`, `lienzo.html`, `lienzo.css`, `consumers.py`, `bloqueos.py`):**
  - Cada colaborador conserva su color único (`color_para_usuario`) en los avatares de presencia (con rol y clase activa), en el resaltador de bloqueo de clases/notas (`--color-colab` + píldora `🔒 Nombre editando`) y en una capa superior `z-index: 5` de cursores remotos estilo Figma (flecha + etiqueta con nombre y limpieza automática al desconectarse).
- **Verificación:** `check`, `makemigrations --check`, `ruff`, `lint-imports` (**14/14 contratos**), **43/43 pruebas Node** y **170 aprobadas** en `pytest` (incluye prueba concurrente con 3 usuarios + cursores/bloqueos con color + `/ws/notificaciones/`).

## 2026-12-17 · Reorganización de carpetas (`Mesa Examinadora\Proyecto_Parciales\`)
- **Nueva ubicación:** el proyecto quedó junto a `app_movil\`, `ia-local\` y `pruebas_ea\`. Las rutas relativas (`..\ia-local`) siguen valiendo.
- **`venv`:** el `.pth` de la instalación editable apuntaba a la carpeta anterior; ahora apunta a `Proyecto_Parciales\Proyecto\src`. Los lanzadores `daphne.exe`, `pytest.exe`, `lint-imports.exe` y `django-admin.exe` apuntan a una ubicación muy antigua del `venv`; hay que reinstalarlos (ver README de la sesión).
- **Rutas actualizadas:** documentación y `ia-local\README.md`.
- **Verificación:**
  - `check` y `makemigrations --check` en verde.
  - `ruff` limpio y `lint-imports` 14/14.
  - `pytest`: 163 aprobadas. La única falla viene de la prueba que busca el DTD de EA en `C:\Program Files (x86)`; se debe al entorno Linux de la revisión, no a un error del proyecto.
  - Node: 42/42.
  - Recorrido funcional: 68/68.
  - Base de la VM: todas las migraciones aplicadas.


## 17-12-2026 — Migración móvil PAQ-08 (app_movil)
- Se preservó Flutter por features y Django Ninja por casos de uso. Se alinearon los contratos REST reales, se añadieron salud sin autenticación, comparación de versiones, propietarios y miembros, modelo UML de lectura e identificadores de actividad.
- Se incorporaron visor nativo reutilizado del parcial, chat grupal/privado, reintentos idempotentes persistidos y perfil con cambio de contraseña y revocación de tokens.
- Migración de esquema nueva: `movil/0002_enviochatmovil.py`; no se ejecutó contra PostgreSQL. Las pruebas agregadas deben ejecutarse con settings.test. La validación real está bloqueada por el intérprete Python ausente del venv y los permisos de escritura del SDK Flutter; no se certifica APK.

**Verificación local:** Dart format 56 archivos, segunda pasada sin cambios; análisis de todo `lib test` sin incidencias; Node editor 42/42 aprobadas. Flutter pub get bloqueado por permisos del lockfile del SDK y Python por la ruta de intérprete del venv; backend/mobile no certificados.


## 17-12-2026 — Revisión PAQ-08 posterior a auditoría de las 18:00
- Se permite `10.0.2.2` únicamente en settings dev, incluso cuando ALLOWED_HOSTS viene de .env, sin modificar la base ni producción.
- Cliente suscrito a `/ws/notificaciones/` con Bearer; recarga bandeja REST al recibir aviso y reconectar, sondeo de respaldo cada minuto y cierre de socket al desmontar sesión. Django emite avisos tras commit y también al guardar/restaurar versiones. El canal personal de notificaciones verifica vigencia de token antes de entregar contenido.
- Flutter usa `flutter_local_notifications` para avisos genéricos del sistema (sin Firebase), con permiso Android 13+ y desugaring Gradle. El visor visible es únicamente SVG, con restablecimiento de zoom. No se eliminaron archivos del visor anterior.
- Validación en entorno disponible: resolución offline de dependencias, `dart analyze lib test` sin incidencias, Ruff limpio, smoke real del socket Dart contra un servidor local (Bearer, evento, desconexión y reconexión). Se añadieron pruebas Flutter y Django. Flutter CLI sigue bloqueado por el lockfile del SDK y el venv por Python inaccesible; ADB no detecta dispositivo. No se aplicaron migraciones ni se certificó APK. Pendiente decisión de alcance sobre confirmar propuestas de IA en móvil.


## 17-12-2026 - PAQ-08: cola global, reconexión y aislamiento de sesión
- MRF16: la cola persistente se sincroniza desde la pantalla principal incluso para chats cerrados. ColaMensajes agrupa envíos concurrentes por sesión/diagrama; guarda el recibo y retira el pendiente dentro de una transacción SQLite. Sin red conserva la cola; un fallo de permiso no bloquea otros diagramas.
- MRF03: configuración sin conexión opcional y dirección del emulador explícita. MRF17: recarga detalle, actividad, versiones y chat al reconectar, sin perder invalidaciones durante una carga.
- La generación local invalida escrituras antiguas y la generación del ClienteApi invalida fallos de transporte de otra sesión; restauración solo con token y perfil; purga transaccional.
- Seis pruebas nuevas de sincronización Flutter. Dart analyzer sin incidencias; smoke puro Dart de fallo de transporte con/sin cambio de sesión aprobado. Flutter test no completó en el entorno. No se ejecutaron migraciones ni se tocó PostgreSQL. Se mantiene el alcance de consulta; confirmación de propuestas solo web.

## 17-12-2026 · Auditoría en vivo de ZIP full-stack generado y corrección de 3 fallos reales (Spring Boot + Flutter)
- **Auditoría ejecutada sobre `a3eo69eq7w-fullstack.zip` (8 clases: `Venta`, `Cuota`, `Cliente`, `EstadoVenta`, `Transaccion`, `Adelanto`, `Producto`, `Inventario`):** confirmado 100 % **Java 17 + Spring Boot 3.3.5** (Maven, Web, JPA, Validation, OpenAPI/Swagger, PostgreSQL/H2) y **Flutter 3 Material 3** (`sqflite`, `http`, `connectivity_plus`, `speech_to_text`).
- **3 fallos reales detectados al levantar el JAR y corregidos en el generador (`reglas_backend.py`, `plan_generacion.py`, `generar_backend/services.py`, `generar_movil/services.py`):**
  1. **HTTP 500 de Jackson por atributos `ID` en mayúsculas:** `a_identificador_java("ID", pascal=False)` generaba `iD` (`getID()`) y al no coincidir con `"id"` inyectaba un segundo `@Id Long id` (`getId()`), rompiendo `EstadoVenta`, `Transaccion` y `Adelanto` en tiempo de ejecución. Ahora normaliza siglas (`ID` → `id`, `CI` → `ci`), deduplica atributos/DTO/relaciones sin distinguir mayúsculas y detecta `@Id` en `ID`/`id`.
  2. **Tildes eliminadas en lugar de normalizarse (`Teléfono` → `telfono`, `Transacción` → `Transaccin`):** añadida normalización Unicode `NFKD` en `a_identificador_java` y `a_snake_case`.
  3. **Slug aleatorio en nombres de paquete/artefacto (`a3eo69eq7w`):** `_construir_opciones` ahora deriva sus valores por defecto desde `opciones_desde_titulo(titulo, slug)` y usa `nombre_artefacto` para el nombre del ZIP.
- **Verificación en vivo tras el fix:** ZIP regenerado desde el mismo diagrama compilado con Maven (`MVN_RC=0`), JAR arrancado en vivo con **200 OK en los 8 endpoints + `/api/asistente/estado` + `/v3/api-docs`**, **201 Created** en `POST /api/estado_ventas` y `POST /api/clientes`, **0 excepciones** en logs; `flutter pub get` + `flutter analyze` (**0 incidencias**) + `flutter test` (**9/9**); monolito con **43/43 Node**, **14/14 contratos `import-linter`**, `ruff` limpio, `check`/`makemigrations` limpios y **173/173 `pytest`**.

## 17-12-2026 · Prueba real ida y vuelta con Enterprise Architect 15.1 (COM)
- **Importación en EA 15.1 real (`LibraryVersion=1514`):** tanto `tienda_electrodomesticos_ea11.xmi` (XMI 1.1) como `tienda_electrodomesticos_ea21.xmi` (XMI 2.1) importaron sin errores creando **8/8 elementos** (`Class`, `Abstract`, `Interface`, `Enumeration` con 3 literales `enum`, `Note`, y `AssociationClass` nativa `sub=17` en XMI 1.1), **7/7 conectores** (incluyendo composición `Aggregation/Strong/agg=2`, herencia, realización, dependencia, asociación con clase asociativa y `NoteLink`) y el **diagrama lógico con las 8 posiciones exactas**.
- **Edición en EA 15.1 y reimportación en Django:** se añadió `descuento: BigDecimal` a `Venta` dentro de EA 15.1, se exportó desde EA en XMI 1.1 (`ea15_exportado_11.xmi`) y XMI 2.1 (`ea15_exportado_21.xmi`), y al reimportar ambos en Django se detectaron y corrigieron 3 detalles finos (`xml_lxml.py`, `xmi_21.py`): PK automática de `id` en clases abstractas, exclusión de `<ownedComment>` dentro de `<uml:Profile>` (`Version:1.0`) y prioridad de orientación `source_agg`/`target_agg` de EA `<connectors>` en XMI 2.1.
- **Verificación tras el ajuste:** ambos XMI exportados por EA 15.1 reimportaron en Django con **7/7 clasificadores**, `descuento: BigDecimal` incluido, **6/6 relaciones con orientación y multiplicidades idénticas**, **1/1 nota** (incluyendo `<EANoteLink>` en XMI 1.1), coordenadas exactas y **0 advertencias**; render visual PNG verificado en EA 15.1 tanto en *Tienda Electrodomésticos* como en el diagrama manuscrito de 8 clases (limpiado `lowerBound="1"` por defecto para evitar ruido `[0..1]` en EA); auditoría pre-VM (`prod.py`, `check --deploy`, `collectstatic`, ASGI, migraciones PostgreSQL 18.7) y batería completa en verde (**43/43 Node**, **14/14 contratos `import-linter`**, `ruff` limpio y **174/174 `pytest`**).


## 17-12-2026 - PAQ-08: tratamiento de mensajes rechazados (posterior a auditoría 19:30)
- Cola SQLite v2 con columna nullable `error_envio` y migración no destructiva. HTTP 400/403/404/422 pasan a estado fallido independiente; el resto de la cola continúa. 429/5xx/red conservan el estado activo. La bandeja desde menú principal y las burbujas de chat permiten reintento manual con el mismo id y descarte previa confirmación.
- Se distingue aceptación POST de lectura GET posterior y se conserva el recibo disponible para fallos de lectura. Timeout de consultas IA 120 s, validación de largo y conservación del borrador, pull-to-refresh en chat.
- Pruebas de regresión de cola, actualización SQLite local, UI y timeout. Análisis estático Dart sin incidencias; smoke del cliente HTTP/recibos 9/9. Flutter test no completó en el entorno actual. Sin cambios en Python, sin migraciones Django aplicadas ni APK certificado.


## 17-12-2026 - PAQ-08: corrección de hallazgos de auditoría de resiliencia
- Contratos HTTP validados, cola humana persistida antes del POST, recuperación de cachés incompatibles, tratamiento de cierre terminal WS, sincronización al reanudar, validación de servidor antes del cambio de sesión, HTTPS remoto y bloqueo de acciones simultáneas.
- Django: el middleware Bearer revalida la identidad antes de procesar mensajes y antes de enviar datos en cualquier socket móvil; 4401 al perder vigencia. No se altera el flujo web con Origin y cookies. Pruebas parametrizadas de entrada y salida en tres rutas.
- Diagnóstico independiente Dart 18/18 conformes (antes 11/18), analizador Dart sin incidencias y Ruff móvil limpio. Flutter y pytest no pudieron completarse en este entorno, por lo que no se certifica la batería integrada ni Android. No se aplicaron migraciones a base real.


## 17-12-2026 · Mejoras tecnológicas de defensa (DDL PostgreSQL 1FN–3FN, QA 2.0 PDF, Telemetría IA/pgvector y Preview fantasma IA)
- **Generación (`generacion/domain/ddl_postgres.py`):** generador físico DDL PostgreSQL 18 (`CREATE TYPE ... ENUM`, `CREATE TABLE` con herencia `JOINED`, `CHECK >= 0`, `FOREIGN KEY`, tablas intermedias N:M e índices) + auditoría de normalización 1FN–3FN, pestaña dedicada en `/generacion/diagramas/<id>/`, endpoint `.sql` (`/generacion/diagramas/<id>/schema.sql`) y archivo `schema-postgresql.sql` incluido dentro del ZIP Spring Boot.
- **QA 2.0 e Informe Técnico PDF (`diagramas`):** reglas de seguridad (`SEGURIDAD_CREDENCIAL_PLANA`), precisión financiera (`PRECISION_MONETARIA`) y arquitectura SRP (`ARQ_GOD_CLASS`) en `domain/reglas.py`, más informe técnico imprimible a PDF (`/diagramas/exportar/<id>/informe-qa/`) accesible desde `Exportar ▾` con diagrama SVG embebido, diccionario completo y hallazgos QA 2.0.
- **Telemetría IA Híbrida y `pgvector` (`asistente_ia` + `inicio`):** métricas reales de balance Local (Ollama RTX) vs Nube (Gemini), tasa de adopción de propuestas y cobertura de vectores nativos en PostgreSQL + acción POST **«Reindexar pgvector ahora»** en `/administracion/?tab=config`.
- **IA visible + Vista previa fantasma en el lienzo (`lienzo.html`, `asistente_editor.js`, `lienzo.css`):** chip superior reactivo (`IA · RTX Local` vs `IA · Gemini Nube`) y previsualización visual translúcida/punteada de clases nuevas, relaciones y nodos modificados/eliminados antes de confirmar cualquier propuesta IA.
- **Verificación local:** `manage.py check` 0 issues, `ruff check src` limpio, `node --check asistente_editor.js` 0 errores, `makemigrations --check` sin pendientes, **`import-linter` 14/14 contratos KEPT**.


## 18-12-2026 · HTTPS Let's Encrypt, presencia atómica Redis, retiro de ficha QR web y actualización documental
- **Colaboración en tiempo real (`41ad46f`):** presencia atómica por canal (`HSET`/`HDEL` en Redis) para tolerar multi-pestaña, cursores sin SQL por frame + `capacity: 1500` (0 `over capacity`), heartbeat `PING_PRESENCIA` y contraste mejorado del chip IA en modo claro.
- **Favicon SVG y modo claro (`b747794`):** favicon oficial en `base.html`, `informe_qa.html` y `/favicon.ico` en Nginx; contraste claro en vista previa IA, informe QA y telemetría admin.
- **HTTPS real con Let's Encrypt:** dominio `https://uml-3-137-160-245.sslip.io/` con certificado válido hasta 18-03-2027, renovación automática `certbot.timer`, redirección `:80 → :443` y `DJANGO_USAR_HTTPS=true` (desbloqueando micrófono, cámara móvil, Web Push y `app_movil`).
- **Retiro de `/ficha-qr/` de la web y QR en `docs/qr/`:** se eliminó la pantalla artificial de ficha QR del menú/rutas web (conservando el QR de compartir cada diagrama en `colaboracion`) y se generaron los códigos QR oficiales en alta resolución (`PNG`/`SVG`) en `docs/qr/` para la documentación formal; actualizado `docs/DOCUMENTACION.md` al estado real.
