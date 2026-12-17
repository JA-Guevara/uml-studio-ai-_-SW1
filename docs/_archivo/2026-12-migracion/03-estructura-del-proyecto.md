# 03 · Estructura del proyecto

Estructura objetivo. Las apps siguen la plantilla de [02-arquitectura](02-arquitectura.md#3-plantilla-de-una-app). `urls · views · forms · services` indica los archivos de cada carpeta de caso de uso.

Los modelos y scripts de IA local se mantienen en `../ia-local/`, carpeta hermana de `Proyecto/`, no dentro del repositorio Django. La carpeta `tests/` de la raíz contiene solo comprobaciones de conexión explícitamente optativas; las pruebas de negocio están dentro de cada app.

```
Proyecto/
├── manage.py
├── pyproject.toml              ← dependencias + contratos de import-linter
├── .env.example
├── .gitignore
├── README.md
├── AGENTS.md                   ← reglas para trabajar el proyecto
│
├── docs/                       ← esta documentación
│
├── deploy/
│   ├── nginx/diagramador.conf
│   └── systemd/diagramador.service
│
└── src/diagramador/
    │
    ├── config/
    │   ├── settings/           base.py · dev.py · prod.py
    │   ├── urls.py             ← incluye el urls.py de cada app
    │   ├── asgi.py             ← HTTP + WebSocket (une los routing.py)
    │   └── wsgi.py
    │
    ├── inicio/                 ← carcasa visual, sin negocio
    │   ├── apps.py · urls.py
    │   ├── features/
    │   │   └── mostrar_inicio/         urls · views
    │   ├── templatetags/interfaz.py
    │   ├── templates/
    │   │   ├── base.html
    │   │   ├── layouts/                acceso · aplicacion · lienzo
    │   │   ├── components/             navbar · campo · boton · toast · modal_confirmacion · icono
    │   │   └── inicio/inicio.html
    │   └── static/
    │       ├── css/global.css
    │       ├── js/global.js
    │       ├── img/iconos.svg
    │       └── vendor/                 htmx · alpinejs · x6
    │
    ├── autenticacion/          ← CU01–CU03
    │   ├── apps.py · urls.py · models.py · admin.py
    │   ├── api.py                      obtener_usuario(id), datos públicos del usuario
    │   ├── domain/
    │   │   ├── reglas.py               normalizar y validar correo/nombre, política de bloqueo
    │   │   ├── errores.py
    │   │   └── contratos.py            DatosRegistro, DatosPerfil
    │   ├── features/
    │   │   ├── registrar_usuario/      urls · views · forms · services
    │   │   ├── iniciar_sesion/         urls · views · forms · services
    │   │   ├── cerrar_sesion/          urls · views   (usa el servicio de iniciar_sesion)
    │   │   ├── iniciar_sesion_google/  urls · views · services
    │   │   └── gestionar_perfil/       urls · views · forms · services
    │   ├── infrastructure/
    │   │   ├── models/                 usuario · managers
    │   │   └── intentos_acceso.py      contador de intentos en caché
    │   ├── migrations/
    │   ├── templates/autenticacion/    registro · login · perfil
    │   └── static/autenticacion/       css · js
    │
    ├── diagramas/              ← CU04–CU06, CU17
    │   ├── apps.py · urls.py · models.py
    │   ├── api.py                      obtener_modelo(id), aplicar_cambios(id, acciones), señales públicas
    │   ├── domain/
    │   │   ├── modelo_uml.py           Clase, Atributo, Metodo, Relacion, Multiplicidad
    │   │   ├── reglas.py               nombres únicos, tipos válidos, herencia sin ciclos
    │   │   ├── errores.py
    │   │   └── contratos.py            CambioLienzo, ResumenDiagrama
    │   ├── features/
    │   │   ├── gestionar_diagramas/    urls · views · forms · services
    │   │   ├── disenar_lienzo/         urls · views · services   (API JSON del lienzo)
    │   │   ├── versionar_diagrama/     urls · views · forms · services
    │   │   └── exportar_imagen/        urls · views · services
    │   ├── infrastructure/
    │   │   └── models/                 diagrama (lienzo JSONB) · version
    │   ├── migrations/
    │   ├── templates/diagramas/        lista · lienzo · versiones
    │   └── static/diagramas/
    │       ├── css/
    │       └── lienzo/                 módulo X6: nodos, relaciones, herramientas, sincronización
    │
    ├── colaboracion/           ← CU07, CU08, CU15, CU16
    │   ├── apps.py · urls.py · routing.py · models.py
    │   ├── api.py                      puede_editar(usuario, diagrama), rol_de(...)
    │   ├── domain/
    │   │   ├── reglas.py               roles y permisos, vencimiento de invitaciones, política de bloqueo
    │   │   ├── errores.py
    │   │   └── contratos.py            EventoTiempoReal, Presencia
    │   ├── features/
    │   │   ├── gestionar_colaboradores/  urls · views · forms · services
    │   │   ├── responder_invitaciones/   urls · views · services   (incluye notificaciones)
    │   │   ├── editar_tiempo_real/       consumers · services       (presencia, bloqueo, sync)
    │   │   └── compartir_enlace/         urls · views · forms · services
    │   ├── infrastructure/
    │   │   ├── models/                 colaborador · invitacion · notificacion · enlace
    │   │   └── bloqueos.py             bloqueo de elementos en caché/Redis
    │   ├── migrations/
    │   ├── templates/colaboracion/     colaboradores · notificaciones · compartir · vista_publica
    │   └── static/colaboracion/
    │
    ├── asistente_ia/           ← CU09, CU10
    │   ├── apps.py · urls.py · routing.py · models.py
    │   ├── api.py
    │   ├── contenedor.py               ÚNICO lugar que importa Ollama / LM Studio / Gemini / Whisper
    │   ├── domain/
    │   │   ├── reglas.py               intenciones, saneador, presupuesto de contexto
    │   │   ├── politica_acciones.py
    │   │   ├── errores.py
    │   │   ├── contratos.py            ResultadoIA, AccionPlanificada, Recomendacion
    │   │   └── puertos.py              ProveedorLenguaje, Transcriptor, LectorVision
    │   ├── features/
    │   │   ├── conversar_asistente/    urls · views · consumers · services
    │   │   ├── confirmar_acciones/     urls · views · services   (llama a diagramas.api)
    │   │   ├── editar_por_voz/         urls · views · services
    │   │   └── imagen_a_diagrama/      urls · views · forms · services
    │   ├── infrastructure/
    │   │   ├── models/                 solicitud_ia · accion_ia
    │   │   ├── proveedores/            ollama · lm_studio · gemini · reglas
    │   │   ├── voz/                    whisper
    │   │   ├── vision/                 ollama_vision · ocr_opencv
    │   │   └── prompts/sistema.md
    │   ├── migrations/
    │   ├── templates/asistente_ia/     panel_asistente · parciales de mensajes y acciones
    │   └── static/asistente_ia/        chat · grabación de voz
    │
    ├── intercambio_xmi/        ← CU11, CU12 (sin tablas)
    │   ├── apps.py · urls.py
    │   ├── api.py
    │   ├── domain/
    │   │   ├── mapeo_uml_xmi.py
    │   │   ├── errores.py
    │   │   └── contratos.py
    │   ├── features/
    │   │   ├── exportar_xmi/           urls · views · services
    │   │   └── importar_xmi/           urls · views · forms · services
    │   ├── infrastructure/xml_lxml.py
    │   └── templates/intercambio_xmi/
    │
    ├── generacion/             ← CU13, CU14
    │   ├── apps.py · urls.py · models.py
    │   ├── api.py
    │   ├── domain/
    │   │   ├── plan_generacion.py      modelo intermedio desde el UML
    │   │   ├── reglas_backend.py       UML → JPA (relaciones, herencia, DTOs)
    │   │   ├── reglas_movil.py         UML → Flutter (pantallas, voz, sincronización)
    │   │   ├── errores.py
    │   │   └── contratos.py
    │   ├── features/
    │   │   ├── generar_backend/        urls · views · forms · services
    │   │   └── generar_movil/          urls · views · forms · services
    │   ├── infrastructure/
    │   │   ├── models/artefacto.py
    │   │   ├── renderizador.py         Jinja2
    │   │   ├── empaquetador_zip.py
    │   │   └── plantillas/
    │   │       ├── backend/            *.java.j2 · pom.xml.j2 · data.sql.j2 · postman.json.j2
    │   │       └── movil/              *.dart.j2 · pubspec.yaml.j2
    │   ├── migrations/
    │   └── templates/generacion/       configurar_backend · configurar_movil
    │
    └── bitacora/               ← CU18
        ├── apps.py · urls.py · models.py
        ├── api.py
        ├── domain/
        │   ├── reglas.py               tipos de evento y cómo describirlos
        │   └── contratos.py
        ├── features/
        │   └── consultar_bitacora/     urls · views · services
        ├── infrastructure/
        │   ├── models/evento.py
        │   └── receptores.py           escucha las señales públicas de las otras apps
        ├── migrations/
        └── templates/bitacora/
```

## Decisiones de tamaño
- `contenedor.py` solo existe en `asistente_ia`, que es la única app con servicios externos. Redis, lxml y Jinja son librerías y se usan desde `infrastructure/`.
- `intercambio_xmi` no tiene `models.py` ni `migrations/`.
- Los consumers van dentro de su feature; el `routing.py` de la app solo los registra.
- La bitácora no la llama nadie: escucha señales. Ninguna app depende de ella.

## Pruebas y otros detalles (decidido en la Fase 0)
- **Pruebas:** `tests/` dentro de cada app que tenga pruebas (hoy `autenticacion/tests/` e `inicio/tests/`, 52 pruebas). `tests/` en la raíz queda solo para las pruebas de conexión real a PostgreSQL y Redis.
- **Nivel `src/`:** se mantiene para no mover el código que ya funciona.
- **`config/utils/`:** utilidades técnicas sin negocio (tipos y excepciones base).
- **`autenticacion/infrastructure/identidad_google.py`** y **`models/cuenta_externa.py`:** marcadores para el inicio de sesión con Google (Fase 1).
