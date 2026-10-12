# Diagramador UML colaborativo

Esqueleto del monolito modular basado en la documentación versión 3 (12 de octubre de 2026).
El código vive en este proyecto; la documentación fuente permanece en OneDrive/Documentacion.

## Desarrollo en Windows

Desde Proyecto:

```powershell
.\venv\Scripts\python.exe -m pip install -e ".[dev]"
Copy-Item .env.example .env
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py runserver
```

Inicio está disponible en /. Los demás módulos tienen estructura y rutas vacías.
Para usar ASGI: `venv\Scripts\daphne.exe diagramador.config.asgi:application`.
Todavía no hay consumers ni funcionalidades de colaboración.

## Antes de crear tablas

El usuario personalizado autenticacion.Usuario está pendiente.
Implementarlo, configurar AUTH_USER_MODEL y crear su primera migración antes de ejecutar migrate
o createsuperuser. El esqueleto aún conserva la configuración de autenticación de Django;
no se ha creado ninguna tabla ni usuario.

## Ambientes

- diagramador.config.settings.base: configuración compartida.
- diagramador.config.settings.dev: SQLite y canal en memoria para revisar el esqueleto local.
- diagramador.config.settings.prod: PostgreSQL/Supabase mediante DATABASE_URL, Redis y HTTPS.

La documentación propone Django 5.2 LTS; el entorno existente usa Django 6.1.2.
Se conserva ese entorno sin actualizar ni degradar Django. La elección definitiva de versión
y su fijación reproducible quedan pendientes.
Dev con SQLite es una facilidad del esqueleto; validar JSONB y concurrencia requiere PostgreSQL.

## Verificaciones

```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\ruff.exe check .
.\venv\Scripts\lint-imports.exe
```

La configuración de pytest queda preparada; las pruebas funcionales se agregarán con los casos de uso.

### Primera prueba de conexión PostgreSQL

Lee DATABASE_URL directamente de Proyecto/.env y ejecuta SELECT 1 en una transacción
de solo lectura. No utiliza fixtures de base de datos de pytest-django, no crea una
base de pruebas ni ejecuta migraciones. No muestra credenciales en los errores.

```powershell
.\venv\Scripts\python.exe -m pytest tests/test_postgresql_connection.py --ds=diagramador.config.settings.dev -q --tb=short
```

Se fuerza settings.dev para que la inicialización de Django no dependa de los
ajustes de despliegue. La conexión probada es la de DATABASE_URL, no SQLite.

### Prueba de conexión Redis

Lee REDIS_URL directamente de Proyecto/.env y comprueba PING/PONG. No crea,
modifica ni elimina claves. Los errores no muestran las credenciales.
Usa tiempos de espera de 5 segundos para conexión y respuesta, sin reintentos.

```powershell
.\venv\Scripts\python.exe -m pytest tests/test_redis_connection.py --ds=diagramador.config.settings.dev -q --tb=short
```

La prueba contacta el Redis de .env, aunque Channels use memoria en settings.dev.

## Despliegue

deploy/ contiene plantillas, no un despliegue ejecutado.
Configurar usuario, rutas, dominio, TLS, variables y Redis antes de utilizarlas.
Supabase se usa como PostgreSQL, no como reemplazo automático de la autenticación del módulo autenticacion.
RLS debe configurarse y verificarse en la base real con el rol del servidor; settings no activa RLS.

## Distribución del código

Los módulos y config viven en src/diagramador/.
Después de moverlos, reinstalar en editable:
```powershell
.\venv\Scripts\python.exe -m pip install --no-deps -e .
```
La instalación declara el paquete diagramador; no se añaden rutas manualmente a sys.path.
Las etiquetas de apps de Django permanecen iguales.
No se crea __init__.py en src/ ni en tests/ de la raíz.
