# 07 — Verificación de entrega

## Repetir las pruebas de forma aislada

Desde la carpeta `Proyecto`, en una sesión con Python 3.12, Node, JDK 17, Maven y Flutter accesibles:

El script `.\deploy\verificar_entrega.ps1` ejecuta las verificaciones automatizadas y se detiene ante un fallo. Agregar `-IntegracionGenerada` para incluir la compilación y prueba del backend generado con Maven, `-Flutter` para generar y preparar Android, ejecutar `flutter pub get`, `flutter analyze` y `flutter test`, y `-APK` para compilar además el APK debug en la carpeta temporal de pytest. Requiere que los ejecutables estén en el PATH. Ejemplo:

```powershell
.\deploy\verificar_entrega.ps1 -IntegracionGenerada -Flutter -APK
```

```powershell
.\venv\Scripts\python.exe -m pip install -e ".[dev]"
.\venv\Scripts\python.exe manage.py check --settings=diagramador.config.settings.test
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run --settings=diagramador.config.settings.test
.\venv\Scripts\ruff.exe check . --no-cache
.\venv\Scripts\lint-imports.exe
.\venv\Scripts\python.exe -m pytest --ds=diagramador.config.settings.test -q
node --test src/diagramador/diagramas/tests/editor_uml.test.cjs
```

`settings.test` usa SQLite en memoria, correo y canales en memoria, sin Redis ni proveedores externos. Nunca se deben ejecutar las pruebas sobre la base de la VM.

## Código generado

La prueba de integración optativa renderiza un modelo, compila su Spring Boot, levanta el JAR en un puerto efímero de localhost y verifica creación, reintento idempotente, consulta, modificación y borrado a través de `/api/sync`:

```powershell
$env:RUN_GENERATED_INTEGRATION = '1'
.\venv\Scripts\python.exe -m pytest --ds=diagramador.config.settings.test src/diagramador/generacion/tests/test_generacion_coordinada.py -v
Remove-Item Env:RUN_GENERATED_INTEGRATION
```

Además, exportar las plantillas ventas, salud y académico y un modelo propio con claves, herencia, asociación y enumeración. Para cada backend: `mvn package`, arrancar el JAR con H2 y probar cada entidad con GET/POST/PUT/DELETE, validación, relaciones y sincronización. La prueba optativa no sustituye esa matriz de modelos.

Para cada app Flutter exportada, desde su carpeta:

```powershell
flutter create --platforms=android --project-name <nombre_del_pubspec> .
flutter pub get
flutter analyze
flutter test
flutter run
```

Verificar en un teléfono real con reconocimiento de español instalado: crear, editar y borrar con voz y confirmación; activar modo avión, ejecutar las operaciones, cerrar y reabrir la aplicación, conectar de nuevo y comprobar los registros en el backend. La disponibilidad del reconocimiento offline depende del dispositivo. Las pruebas de Flutter incluyen SQLite real vía FFI y confirmaciones de sincronización; no equivalen a una prueba física de Android.

Al usar comandos de voz para editar/eliminar se exige seleccionar el registro. Cambiar la URL solamente para el mismo backend generado: la cola local no tiene aún un identificador de servidor persistente, por lo que usar otra base con operaciones pendientes requiere una verificación manual. Se rechazan respuestas de lectura con identificadores ausentes/duplicados; no se reemplaza la caché ante una lectura inválida.

## Streaming IA

Con dos sesiones del mismo diagrama, enviar una consulta desde una y observar los fragmentos provisionalmente solo en la sesión solicitante. Comprobar que el segundo integrante recibe el mensaje/acciones solo después del guardado; cancelar antes de la validación y verificar que no se crean mensajes ni propuestas; simular una desconexión o error del proveedor y verificar que se limpia el borrador. `test_streaming.py` contiene fixtures NDJSON y SSE; `test_flujo_ia.py` cubre una cancelación por WebSocket. No se han certificado aún con pytest ni proveedores reales en esta sesión.

La base H2 recibe datos de demostración en el arranque; en PostgreSQL el SQL inicial se desactiva por defecto para no reinsertar semillas en datos persistentes. El puerto del backend en Docker se publica en localhost por defecto: usar `adb reverse tcp:8080 tcp:8080` para el teléfono USB. No publicar sin autenticación ni protección de red.

## PostgreSQL y RAG

La migración `asistente_ia.0002_embedding_vector` añade el identificador de modelo de embeddings y una columna nativa `vector` en PostgreSQL. Antes de aplicarla, el administrador debe verificar que `pgvector` está disponible, respaldar la base y confirmar los permisos de instalación de la extensión. La migración SQLite solo añade el campo de modelo.

Consulta de comprobación (solo lectura, por el administrador):

```sql
SELECT name, default_version, installed_version
FROM pg_available_extensions WHERE name = 'vector';
```

`PGVECTOR_ENABLED=false` conserva el camino JSON. Activarlo únicamente después de verificar la migración y consulta nativa. La ausencia o error del proveedor de embeddings no impide el uso del motor local. No se mezclan hashes locales con vectores de diferentes modelos o dimensiones.

Las pruebas de conexión en `tests/` quedan excluidas del recorrido normal. Solo después de autorización para consultar los servicios reales, ejecutar desde `Proyecto`:

```powershell
$env:RUN_EXTERNAL_PROBES = '1'
.\venv\Scripts\python.exe -m pytest --ds=diagramador.config.settings.test tests -q
Remove-Item Env:RUN_EXTERNAL_PROBES
```

Las pruebas realizan `SELECT` en PostgreSQL y `PING` en Redis, sin escribir datos. `RUN_PGVECTOR_PROBE=1` añade la consulta a pgvector ya migrado; no instala una extensión ni aplica una migración. El resultado de conexión no demuestra que los puertos estén cerrados al acceso público: esa comprobación corresponde al administrador de la VM.

## Registro del 16-12-2026 — nueva revisión

| Comprobación | Evidencia de esta intervención |
|---|---|
| Ruff | Correcto |
| Sintaxis JavaScript y pruebas del editor con Node | Correcto: 5 pruebas de fusión y conflicto |
| Sintaxis Dart de plantillas con sustituciones mínimas | Correcto; no es la compilación del ZIP completo |
| Cola Dart en memoria | 6 comprobaciones de comportamiento correctas |
| Django, pytest, import-linter y migraciones | Pendiente: el intérprete base del venv no es accesible desde la sesión aislada |
| Compilación de Spring Boot regenerado | Pendiente: Maven no está disponible en PATH de esta sesión |
| Flutter completo y SQLite FFI | Pendiente: ejecutar sobre el ZIP real con el SDK y dependencias |
| Pruebas de PostgreSQL/pgvector, Redis, Gemini, Ollama, voz y dos clientes reales | Pendiente; ninguna conexión a la VM fue modificada |

Los resultados de las auditorías anteriores siguen siendo evidencia histórica de esas versiones, no de las plantillas modificadas posteriormente. No declarar el 100 % de cumplimiento ni desplegar hasta repetir los pasos pendientes. Las reglas de negocio UML declaradas como texto siguen siendo especificaciones; no constituyen por sí mismas código de negocio ejecutado.

## Registro posterior - streaming y Flutter

Ruff correcto; Node 7/7; seis comprobaciones Dart del intérprete de comandos de voz y cuatro de sincronización con transporte/memoria simulados. Seis plantillas Dart tienen sintaxis válida con sustituciones mínimas. La verificación de entrega desactiva explícitamente los probes externos aunque el entorno los hubiese activado. Las pruebas Python añadidas, el ZIP móvil completo y las integraciones reales siguen pendientes. Véase [08-seguimiento-rf](08-seguimiento-rf.md).
