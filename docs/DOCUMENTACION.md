# Diagramador UML colaborativo — Documentación técnica

**Ingeniería de Software I · UAGRM · 2-2026 · Mesa examinadora**
**Versión del documento:** 17-12-2026. Describe el código tal como está en `Mesa Examinadora\Proyecto_Parciales\Proyecto`. Las tablas de rutas, modelos y API se generaron leyendo el proyecto.

---

## Índice
1. [Qué es](#1-qué-es)
2. [Requisitos y estado](#2-requisitos-y-estado)
3. [Arquitectura](#3-arquitectura)
4. [Estructura del proyecto](#4-estructura-del-proyecto)
5. [Módulos (apps)](#5-módulos-apps)
6. [Datos](#6-datos)
7. [Tiempo real](#7-tiempo-real)
8. [Inteligencia artificial](#8-inteligencia-artificial)
9. [Configuración (`.env`)](#9-configuración-env)
10. [Cómo ejecutar](#10-cómo-ejecutar)
11. [Infraestructura (VM de AWS)](#11-infraestructura-vm-de-aws)
12. [Calidad y verificación](#12-calidad-y-verificación)
13. [Forma de trabajo](#13-forma-de-trabajo)
14. [Pendientes y deuda técnica](#14-pendientes-y-deuda-técnica)
15. [Decisiones de arquitectura (ADR)](#15-decisiones-de-arquitectura-adr)

---

## 1. Qué es

Herramienta CASE web para **diseñar diagramas de clases UML 2.5 en equipo y en tiempo real**, con un **asistente de IA** que propone cambios por texto, voz o foto. A partir del modelo, la herramienta:
- **intercambia XMI** con Enterprise Architect,
- **genera un backend Spring Boot** (JPA, DTO, servicios, controladores, SQL, Postman y `/api/sync`),
- **genera una app Flutter** con CRUD, voz en el dispositivo, SQLite y cola de sincronización sin conexión.

| Aspecto | Decisión |
|---|---|
| Forma | **Monolito modular en Django 6** (ASGI con Channels y Daphne) |
| Organización | Arquitectura que grita + vertical slicing + clean architecture |
| Datos | PostgreSQL (relacional, JSONB y pgvector) y Redis (Channels, bloqueos, caché y Streams) |
| Interfaz | Plantillas de Django + HTMX + Alpine.js; lienzo en SVG propio |
| Único servicio externo | **IA**: Ollama, LM Studio y Whisper en la PC (carpeta hermana `..\ia-local`) o Gemini/API compatible con OpenAI. Sin IA, funciona el motor de reglas |

**Actores:** Visitante, Propietario, Editor, Lector (los tres últimos son roles por diagrama), Asistente IA, Enterprise Architect.

**Fuera de alcance:** inicio de sesión con Google y perfil ampliado (descartados), generación de frontend web, otros diagramas UML y publicación en tiendas.

---

## 2. Requisitos y estado

Catálogo RF01–RF39. Leyenda:
- ✅ verificado funcionando con pruebas o recorrido.
- ⚠️ implementado, pero con limitaciones o sin verificar con servicios reales.

| PAQ · app | RF | Requisito | Estado |
|---|---|---|---|
| PAQ-01 · `autenticacion` | RF01 | Registro con validación en vivo | ✅ |
| | RF02 | Inicio de sesión con bloqueo tras 5 intentos (15 min) | ✅ |
| | RF03 | Cierre de sesión seguro (POST + CSRF) | ✅ |
| PAQ-02 · `diagramas` | RF04 | Crear diagrama vacío o desde plantilla (académico, ventas, salud) | ✅ |
| | RF05 | Listar y buscar diagramas propios y compartidos | ✅ |
| | RF06 | Renombrar, duplicar, eliminar (lógico) y marcar como plantilla | ✅ |
| | RF07 | Clases, interfaces, abstractas y enumeraciones con atributos y métodos | ✅ |
| | RF08 | Relaciones UML 2.5 con multiplicidades, roles y clase asociativa | ⚠️ Acepta una segunda relación entre las mismas clases si cambia la etiqueta |
| | RF09 | Notas | ✅ |
| | RF10 | Reglas de negocio por método | ⚠️ Se guardan y exportan, pero no se convierten en código |
| | RF11 | Deshacer/rehacer, zoom, paneo y atajos | ✅ Pruebas Node |
| | RF12 | Validador con puntaje y explicaciones | ✅ |
| | RF13 | Versiones: guardar, comparar y restaurar | ✅ |
| | RF14 | Exportar SVG (servidor) y PNG (navegador) | ✅ |
| PAQ-03 · `colaboracion` | RF15 | Invitar por correo con rol y vencimiento; revocar | ✅ |
| | RF16 | Aceptar o rechazar invitaciones; bandeja de notificaciones; Web Push opcional | ✅ |
| | RF17 | Cambiar rol y retirar colaboradores, también con el WebSocket abierto | ✅ |
| | RF18 | Permisos: el externo no tiene acceso y el lector solo lee | ✅ |
| | RF19 | Tiempo real: presencia, cursores, difusión y reconexión | ✅ |
| | RF20 | Bloqueo por elemento (423) y control de revisión (409) | ✅ |
| | RF21 | Enlace compartido con vencimiento, usos y QR; vista pública; unirse | ✅ |
| PAQ-04 · `asistente_ia` | RF22 | Chat grupal y privado; la IA responde con `@IA` o con el botón | ✅ |
| | RF23 | Editar por texto con propuestas que se confirman | ⚠️ El motor de reglas no entiende todas las frases; un LLM cubre el resto |
| | RF24 | Editar por voz (Whisper o transcripción de la API) | ⚠️ Falta probar la transcripción real |
| | RF25 | Foto o manuscrito a diagrama | ⚠️ Sin proveedor de visión solo usa la heurística |
| | RF26 | «¿Qué hizo cada uno?», «¿qué le falta?» y observador proactivo | ✅ |
| | RF27 | Tutor: tour y explicaciones | ✅ |
| | RF28 | IA híbrida con rotación ante 429 y streaming | ⚠️ Probado con el motor de reglas; faltan proveedores reales |
| | RF29 | Base de conocimiento con embeddings (pgvector opcional) | ⚠️ La migración vectorial no está aplicada en la VM |
| PAQ-05 · `intercambio_xmi` | RF30 | Exportar XMI para Enterprise Architect, con vista previa | ✅ |
| | RF31 | Importar XMI (rechaza DTD/XXE y archivos > 10 MB) | ✅ Falta probarlo con EA abierto |
| PAQ-06 · `generacion` | RF32 | Panel con preflight, explorador de código y vista previa móvil | ✅ |
| | RF33 | Backend Spring Boot completo | ✅ Compila, arranca y pasa CRUD (prueba optativa con Maven) |
| | RF34 | Sincronización sin conexión en el backend (`/api/sync`) | ✅ |
| | RF35 | App Flutter: CRUD, SQLite con cola, voz en el dispositivo y tema | ⚠️ Falta compilarla con el SDK de Flutter |
| | RF36 | ZIP de backend, Flutter y full-stack | ✅ |
| PAQ-07 · `bitacora` · `inicio` | RF37 | Bitácora de actividad y aportes por integrante | ✅ |
| | RF38 | Ficha de entrega con QR | ✅ |
| | RF39 | Panel de inicio | ✅ |

---

## 3. Arquitectura

### 3.1 Tres ideas combinadas
| Idea | Cómo se aplica |
|---|---|
| **Arquitectura que grita** | Cada app es un paquete del negocio (`diagramas`, `colaboracion`…) y cada carpeta de `features/` es un caso de uso. El árbol dice **qué hace** el sistema. |
| **Vertical slicing** | Un caso de uso vive completo en `features/<caso>/`: `urls.py`, `views.py`, `forms.py`, `consumers.py` y `services.py`. |
| **Clean architecture** | Dentro de cada app las dependencias van hacia adentro: presentación → aplicación → dominio. La infraestructura implementa lo que el dominio pide (puertos). |

### 3.2 Capas dentro de una app
| Capa | Dónde | Contiene | Puede importar |
|---|---|---|---|
| Presentación | `features/<caso>/views.py`, `forms.py`, `urls.py`, `consumers.py`; `templates/<app>/`; `static/<app>/` | Recibe la petición y responde | Su `services.py` |
| Aplicación | `features/<caso>/services.py` | El caso de uso | `domain/`, `infrastructure/` de su app, `contenedor.py`, `api.py` de apps de abajo |
| Dominio | `domain/` | Reglas, errores, contratos y puertos en **Python puro** | Nada fuera de `domain/` |
| Infraestructura | `infrastructure/` | Modelos ORM, Redis, lxml, Jinja, proveedores de IA | `domain/` |

### 3.3 Plantilla de una app
```
<app>/
├── apps.py            ← en ready(): conecta receptores y registra puertos
├── urls.py            ← junta las rutas de cada feature
├── routing.py         ← solo con WebSocket
├── models.py          ← reexporta los modelos de infrastructure/models (Django lo exige)
├── api.py             ← ÚNICA puerta para otras apps (funciones y señales públicas)
├── contenedor.py      ← solo si recibe implementaciones externas (asistente_ia, diagramas)
├── admin.py
├── domain/            ← reglas.py · errores.py · contratos.py · puertos.py
├── features/<caso>/   ← urls · views · forms · consumers · services
├── infrastructure/    ← models/ · adaptadores (Redis, lxml, Jinja, IA…)
├── migrations/
├── templates/<app>/
├── static/<app>/
└── tests/
```

### 3.4 Reglas (las vigila import-linter)
1. **La vista solo llama a su `services.py`.** Las vistas y los consumers no tocan el ORM.
2. **`services.py` usa el ORM de su propia app**; lo externo entra por un puerto.
3. **La IA externa solo se importa en `asistente_ia/contenedor.py`.**
4. **Una app solo importa `otra_app.api`.**
5. **`domain/` no importa Django** ni la infraestructura.
6. **Las dependencias entre apps van solo hacia abajo** (sin ciclos), según §3.5.

### 3.5 Orden de las apps (capas)
```
inicio                                     ← portada: compone las API de las demás
  │
asistente_ia · intercambio_xmi · generacion  ← independientes entre sí
  │
bitacora                                   ← escribe escuchando señales; se lee desde arriba
  │
colaboracion                               ← roles, invitaciones, enlaces, tiempo real
  │
diagramas                                  ← núcleo: modelo UML, lienzo, versiones
  │
autenticacion                              ← usuarios
```
`diagramas` **no importa a ninguna otra app**. Lo que necesita de arriba lo recibe por **puertos registrados**:

| Puerto (`diagramas/domain/puertos.py`) | Lo implementa | Se registra en | Para qué |
|---|---|---|---|
| `ControlAcceso` | `colaboracion.api` | `ColaboracionConfig.ready()` | Rol, ver/editar, bloqueos, diagramas compartidos, invitaciones y enlace inicial |
| `AsistenteModelos` | `asistente_ia.api` | `AsistenteIaConfig.ready()` | Crear un diagrama desde una foto o una descripción |
| `ImportadorXMI` | `intercambio_xmi.api` | `IntercambioXmiConfig.ready()` | Crear un diagrama desde un archivo XMI |

### 3.6 Comunicación entre apps
- **Llamada a `api.py`** cuando se necesita una respuesta (siempre hacia abajo).
- **Señales públicas** cuando solo se avisa de que algo pasó. `diagramas` emite `diagrama_creado`, `diagrama_modificado`, `version_guardada` y `version_restaurada`; `colaboracion` emite `evento_colaboracion`. Las escuchan `colaboracion` (difusión por WebSocket), `bitacora` (registro) y `asistente_ia` (observador proactivo), cada una en su `infrastructure/receptores.py`.

### 3.7 Contratos de import-linter (`pyproject.toml`)
13 contratos:
- Capas entre apps · las dependencias van solo hacia abajo (sin ciclos)
- Regla 5 · domain/ es Python puro: sin Django, Channels, config, features ni infrastructure
- Capas · infrastructure/ no depende de features/
- Regla 4 · inicio solo usa otras apps por su api.py
- Regla 4 · autenticacion solo usa otras apps por su api.py
- Regla 4 · diagramas solo usa otras apps por su api.py
- Regla 4 · colaboracion solo usa otras apps por su api.py
- Regla 4 · asistente_ia solo usa otras apps por su api.py
- Regla 4 · intercambio_xmi solo usa otras apps por su api.py
- Regla 4 · generacion solo usa otras apps por su api.py
- Regla 4 · bitacora solo usa otras apps por su api.py
- Regla 3 · la IA externa solo se importa en asistente_ia/contenedor.py
- config/utils es técnico: sin negocio

---

## 4. Estructura del proyecto

```
Mesa Examinadora\
├── Proyecto_Principal\          ← proyecto principal de la materia (aparte)
└── Proyecto_Parciales\
    ├── Proyecto\                ← este repositorio (Django)
    │   ├── manage.py · pyproject.toml · .env.example · .gitignore
    │   ├── README.md · AGENTS.md · CLAUDE.md
    │   ├── deploy\              ← nginx y systemd
    │   ├── docs\                ← esta documentación, decisiones (ADR) y bitácora
    │   ├── src\diagramador\     ← el código (paquete instalable)
    │   ├── tests\               ← pruebas transversales: conexiones reales (opcionales) y capa de canales
    │   └── venv\                ← entorno virtual (fuera de git)
    ├── app_movil\               ← app Flutter del diagramador (consume la API de Django)
    ├── ia-local\                ← IA local (Ollama + modelos), FUERA del repositorio
    └── pruebas_ea\              ← archivos XMI de prueba con Enterprise Architect
```

Código (`src/diagramador/`, sin `__init__.py`, migraciones ni librerías de terceros):
```
src/diagramador/
├── asistente_ia/
│   ├── domain/
│   │   ├── contratos.py
│   │   ├── errores.py
│   │   ├── politica_acciones.py
│   │   ├── puertos.py
│   │   ├── reglas.py
│   │   └── vision_uml.py
│   ├── features/
│   │   ├── confirmar_acciones/  services · urls · views
│   │   ├── conversar_asistente/  consumers · services · urls · views
│   │   ├── editar_por_voz/  services · urls · views
│   │   └── imagen_a_diagrama/  forms · services · urls · views
│   ├── infrastructure/
│   │   ├── models/
│   │   │   └── asistente.py
│   │   ├── prompts/
│   │   │   └── sistema.md
│   │   ├── proveedores/
│   │   │   ├── _base.py
│   │   │   ├── embeddings.py
│   │   │   ├── gemini.py
│   │   │   ├── lm_studio.py
│   │   │   ├── ollama.py
│   │   │   ├── openai_compatible.py
│   │   │   ├── reglas.py
│   │   │   └── streaming.py
│   │   ├── vision/
│   │   │   ├── heuristica.py
│   │   │   └── ollama_vision.py
│   │   ├── voz/
│   │   │   ├── openai_audio.py
│   │   │   └── whisper.py
│   │   ├── rag.py
│   │   └── receptores.py
│   ├── static/  (1 archivos)
│   ├── templates/  (1 archivos)
│   ├── tests/  (7 archivos)
│   ├── admin.py
│   ├── api.py
│   ├── apps.py
│   ├── contenedor.py
│   ├── models.py
│   ├── routing.py
│   └── urls.py
├── autenticacion/
│   ├── domain/
│   │   ├── contratos.py
│   │   ├── errores.py
│   │   └── reglas.py
│   ├── features/
│   │   ├── cerrar_sesion/  urls · views
│   │   ├── iniciar_sesion/  forms · services · urls · views
│   │   └── registrar_usuario/  forms · services · urls · views
│   ├── infrastructure/
│   │   ├── models/
│   │   │   ├── managers.py
│   │   │   └── usuario.py
│   │   └── intentos_acceso.py
│   ├── static/  (2 archivos)
│   ├── templates/  (3 archivos)
│   ├── tests/  (8 archivos)
│   ├── admin.py
│   ├── api.py
│   ├── apps.py
│   ├── models.py
│   └── urls.py
├── bitacora/
│   ├── domain/
│   │   ├── contratos.py
│   │   └── reglas.py
│   ├── features/
│   │   └── consultar_bitacora/  services · urls · views
│   ├── infrastructure/
│   │   ├── models/
│   │   │   └── evento.py
│   │   ├── consultas.py
│   │   ├── receptores.py
│   │   └── redis_streams.py
│   ├── templates/  (2 archivos)
│   ├── tests/  (2 archivos)
│   ├── admin.py
│   ├── api.py
│   ├── apps.py
│   ├── models.py
│   └── urls.py
├── colaboracion/
│   ├── domain/
│   │   ├── contratos.py
│   │   ├── errores.py
│   │   └── reglas.py
│   ├── features/
│   │   ├── compartir_enlace/  forms · services · urls · views
│   │   ├── editar_tiempo_real/  consumers · services
│   │   ├── gestionar_colaboradores/  forms · services · urls · views
│   │   └── responder_invitaciones/  services · urls · views
│   ├── infrastructure/
│   │   ├── models/
│   │   │   ├── colaborador.py
│   │   │   ├── enlace.py
│   │   │   ├── invitacion.py
│   │   │   ├── notificacion.py
│   │   │   └── tokens.py
│   │   ├── bloqueos.py
│   │   ├── receptores.py
│   │   └── web_push.py
│   ├── templates/  (5 archivos)
│   ├── tests/  (3 archivos)
│   ├── admin.py
│   ├── api.py
│   ├── apps.py
│   ├── models.py
│   ├── routing.py
│   └── urls.py
├── config/
│   ├── settings/
│   │   ├── base.py
│   │   ├── dev.py
│   │   ├── prod.py
│   │   ├── redis_channels.py
│   │   └── test.py
│   ├── utils/
│   │   ├── exceptions.py
│   │   ├── qr.py
│   │   └── types.py
│   ├── asgi.py
│   ├── urls.py
│   └── wsgi.py
├── diagramas/
│   ├── domain/
│   │   ├── concurrencia.py
│   │   ├── contratos.py
│   │   ├── errores.py
│   │   ├── modelo_uml.py
│   │   ├── puertos.py
│   │   ├── reglas.py
│   │   └── svg.py
│   ├── features/
│   │   ├── disenar_lienzo/  services · urls · views
│   │   ├── exportar_imagen/  services · urls · views
│   │   ├── gestionar_diagramas/  forms · services · urls · views
│   │   └── versionar_diagrama/  forms · services · urls · views
│   ├── infrastructure/
│   │   └── models/
│   │       ├── diagrama.py
│   │       └── version.py
│   ├── static/  (5 archivos)
│   ├── templates/  (5 archivos)
│   ├── tests/  (8 archivos)
│   ├── admin.py
│   ├── api.py
│   ├── apps.py
│   ├── contenedor.py
│   ├── models.py
│   └── urls.py
├── generacion/
│   ├── domain/
│   │   ├── contratos.py
│   │   ├── errores.py
│   │   ├── plan_generacion.py
│   │   ├── reglas_backend.py
│   │   ├── reglas_movil.py
│   │   └── tema_flutter.py
│   ├── features/
│   │   ├── generar_backend/  forms · services · urls · views
│   │   └── generar_movil/  forms · services · urls · views
│   ├── infrastructure/
│   │   ├── models/
│   │   │   └── artefacto.py
│   │   ├── plantillas/  (28 archivos)
│   │   ├── empaquetador_zip.py
│   │   └── renderizador.py
│   ├── templates/  (1 archivos)
│   ├── tests/  (2 archivos)
│   ├── admin.py
│   ├── api.py
│   ├── apps.py
│   ├── models.py
│   └── urls.py
├── inicio/
│   ├── features/
│   │   └── mostrar_inicio/  services · urls · views
│   ├── static/  (6 archivos)  (vendor: htmx · alpinejs)
│   ├── templates/  (19 archivos)
│   ├── templatetags/
│   │   └── interfaz.py
│   ├── tests/  (2 archivos)
│   ├── apps.py
│   └── urls.py
└── intercambio_xmi/
    ├── domain/
    │   ├── contratos.py
    │   ├── errores.py
    │   └── mapeo_uml_xmi.py
    ├── features/
    │   ├── exportar_xmi/  services · urls · views
    │   └── importar_xmi/  forms · services · urls · views
    ├── infrastructure/
    │   └── xml_lxml.py
    ├── templates/  (1 archivos)
    ├── tests/  (3 archivos)
    ├── api.py
    ├── apps.py
    └── urls.py
```

Notas:
- `staticfiles/` **no existe en el repositorio**: la genera `collectstatic` en el servidor y la sirve Nginx.
- `src/diagramador_uml.egg-info/` la crea `pip install -e .` y no se borra (está en `.gitignore`).

---

## 5. Módulos (apps)

### 5.1 Responsabilidades y casos de uso
| App | Paquete | Casos de uso (`features/`) | Datos propios |
|---|---|---|---|
| `inicio` | Portada | `mostrar_inicio` (inicio, panel, ficha QR, `/ping/`) | — |
| `autenticacion` | PAQ-01 | `registrar_usuario`, `iniciar_sesion`, `cerrar_sesion` | Usuario |
| `diagramas` | PAQ-02 | `gestionar_diagramas`, `disenar_lienzo`, `versionar_diagrama`, `exportar_imagen` | Diagrama, VersionDiagrama |
| `colaboracion` | PAQ-03 | `gestionar_colaboradores`, `responder_invitaciones`, `compartir_enlace`, `editar_tiempo_real` | Colaborador, Invitación, Enlace, Notificación, SuscripciónPush |
| `asistente_ia` | PAQ-04 | `conversar_asistente`, `confirmar_acciones`, `editar_por_voz`, `imagen_a_diagrama` | Mensaje, SolicitudAcción, DocumentoConocimiento |
| `intercambio_xmi` | PAQ-05 | `exportar_xmi`, `importar_xmi` | — |
| `generacion` | PAQ-06 | `generar_backend`, `generar_movil` | ArtefactoGenerado |
| `bitacora` | PAQ-07 | `consultar_bitacora` | EventoBitacora |

### 5.2 API pública de cada app (`api.py`)
| App | Funciones | Señales |
|---|---|---|
| `autenticacion` | `obtener_usuario`, `buscar_por_correo`, `datos_publicos`, `listar_datos_publicos` | — |
| `diagramas` | `verificar_bloqueos_mutacion`, `obtener_diagrama_resumen`, `obtener_diagrama_por_slug`, `obtener_propietario_id`, `obtener_modelo`, `obtener_tema_flutter`, `guardar_tema_flutter`, `validar_modelo_actual`, `previsualizar_operaciones`, `aplicar_cambios`, `reemplazar_modelo`, `crear_diagrama_desde_modelo`, `listar_diagramas_de_usuario`, `obtener_svg_diagrama`, `registrar_control_acceso`, `registrar_asistente_modelos`, `registrar_importador_xmi` | `diagrama_creado`, `diagrama_modificado`, `version_guardada`, `version_restaurada` |
| `colaboracion` | `rol_de`, `puede_ver`, `puede_editar`, `listar_diagramas_compartidos`, `listar_miembros_diagrama`, `obtener_bloqueo_elemento`, `listar_bloqueos_diagrama`, `contar_invitaciones_pendientes`, `contar_notificaciones_no_leidas`, `obtener_matriz_permisos`, `enviar_invitaciones_iniciales`, `crear_enlace_inicial` | `evento_colaboracion` |
| `asistente_ia` | `estado_salud`, `extraer_operaciones_desde_imagen`, `registrar_revision_desde_imagen`, `generar_operaciones_desde_texto` | — |
| `intercambio_xmi` | `exportar_modelo_xmi`, `importar_modelo_xmi` | — |
| `generacion` | `previsualizar_archivos_modelo` | — |
| `bitacora` | `actividad_global_diagramas`, `actividad_reciente_diagrama` | — |

### 5.3 Rutas HTTP
Además: `/admin/` (administración de Django) y dos WebSocket (§7).

**inicio**

| Ruta | Nombre | Caso de uso |
|---|---|---|
| `/` | `inicio:inicio` | `mostrar_inicio` |
| `/ficha-qr/` | `inicio:ficha_qr` | `mostrar_inicio` |
| `/ping/` | `inicio:ping` | `mostrar_inicio` |

**autenticacion**

| Ruta | Nombre | Caso de uso |
|---|---|---|
| `/autenticacion/registro/` | `autenticacion:registrar_usuario` | `registrar_usuario` |
| `/autenticacion/registro/validar/<str:campo>/` | `autenticacion:validar_campo_registro` | `registrar_usuario` |
| `/autenticacion/login/` | `autenticacion:iniciar_sesion` | `iniciar_sesion` |
| `/autenticacion/logout/` | `autenticacion:cerrar_sesion` | `cerrar_sesion` |

**diagramas**

| Ruta | Nombre | Caso de uso |
|---|---|---|
| `/diagramas/` | `diagramas:lista` | `gestionar_diagramas` |
| `/diagramas/crear/` | `diagramas:crear` | `gestionar_diagramas` |
| `/diagramas/<uuid:diagrama_id>/renombrar/` | `diagramas:renombrar` | `gestionar_diagramas` |
| `/diagramas/<uuid:diagrama_id>/duplicar/` | `diagramas:duplicar` | `gestionar_diagramas` |
| `/diagramas/<uuid:diagrama_id>/plantilla/` | `diagramas:alternar_plantilla` | `gestionar_diagramas` |
| `/diagramas/<uuid:diagrama_id>/eliminar/` | `diagramas:eliminar` | `gestionar_diagramas` |
| `/diagramas/lienzo/editor/<slug:slug>/` | `diagramas:lienzo` | `disenar_lienzo` |
| `/diagramas/lienzo/api/<uuid:diagrama_id>/modelo/` | `diagramas:api_modelo` | `disenar_lienzo` |
| `/diagramas/lienzo/api/<uuid:diagrama_id>/validar/` | `diagramas:api_validar` | `disenar_lienzo` |
| `/diagramas/lienzo/api/<uuid:diagrama_id>/clases/<str:clase_id>/metodos/<str:metodo_id>/especificacion/` | `diagramas:api_especificacion_metodo` | `disenar_lienzo` |
| `/diagramas/versiones/<uuid:diagrama_id>/` | `diagramas:versiones` | `versionar_diagrama` |
| `/diagramas/versiones/<uuid:diagrama_id>/guardar/` | `diagramas:guardar_version` | `versionar_diagrama` |
| `/diagramas/versiones/<uuid:diagrama_id>/restaurar/<uuid:version_id>/` | `diagramas:restaurar_version` | `versionar_diagrama` |
| `/diagramas/versiones/<uuid:diagrama_id>/comparar/` | `diagramas:comparar_versiones` | `versionar_diagrama` |
| `/diagramas/exportar/<uuid:diagrama_id>/svg/` | `diagramas:exportar_svg` | `exportar_imagen` |

**colaboracion**

| Ruta | Nombre | Caso de uso |
|---|---|---|
| `/colaboracion/diagramas/<uuid:diagrama_id>/equipo/` | `colaboracion:equipo` | `gestionar_colaboradores` |
| `/colaboracion/diagramas/<uuid:diagrama_id>/colaboradores/` | `colaboracion:colaboradores` | `gestionar_colaboradores` |
| `/colaboracion/diagramas/<uuid:diagrama_id>/colaboradores/<uuid:colaborador_id>/rol/` | `colaboracion:cambiar_rol` | `gestionar_colaboradores` |
| `/colaboracion/diagramas/<uuid:diagrama_id>/colaboradores/<uuid:colaborador_id>/retirar/` | `colaboracion:retirar_colaborador` | `gestionar_colaboradores` |
| `/colaboracion/diagramas/<uuid:diagrama_id>/invitaciones/<uuid:invitacion_id>/revocar/` | `colaboracion:revocar_invitacion` | `gestionar_colaboradores` |
| `/colaboracion/invitaciones/` | `colaboracion:mis_invitaciones` | `responder_invitaciones` |
| `/colaboracion/invitaciones/<uuid:invitacion_id>/aceptar/` | `colaboracion:aceptar_invitacion` | `responder_invitaciones` |
| `/colaboracion/invitaciones/<uuid:invitacion_id>/rechazar/` | `colaboracion:rechazar_invitacion` | `responder_invitaciones` |
| `/colaboracion/notificaciones/resumen/` | `colaboracion:resumen_notificaciones` | `responder_invitaciones` |
| `/colaboracion/notificaciones/<uuid:notificacion_id>/leida/` | `colaboracion:marcar_notificacion` | `responder_invitaciones` |
| `/colaboracion/notificaciones/leidas/` | `colaboracion:marcar_todas_leidas` | `responder_invitaciones` |
| `/colaboracion/push/suscribir/` | `colaboracion:suscribir_push` | `responder_invitaciones` |
| `/colaboracion/diagramas/<uuid:diagrama_id>/compartir/` | `colaboracion:compartir` | `compartir_enlace` |
| `/colaboracion/diagramas/<uuid:diagrama_id>/compartir/<uuid:enlace_id>/revocar/` | `colaboracion:revocar_enlace` | `compartir_enlace` |
| `/colaboracion/compartido/<str:token>/` | `colaboracion:vista_publica` | `compartir_enlace` |
| `/colaboracion/unirse/<str:token>/` | `colaboracion:unirse_enlace` | `compartir_enlace` |

**asistente_ia**

| Ruta | Nombre | Caso de uso |
|---|---|---|
| `/asistente-ia/salud/` | `asistente_ia:salud` | `conversar_asistente` |
| `/asistente-ia/conversar/<uuid:diagrama_id>/` | `asistente_ia:conversar` | `conversar_asistente` |
| `/asistente-ia/confirmar/<uuid:diagrama_id>/` | `asistente_ia:confirmar` | `confirmar_acciones` |
| `/asistente-ia/voz/<uuid:diagrama_id>/` | `asistente_ia:voz` | `editar_por_voz` |
| `/asistente-ia/imagen/<uuid:diagrama_id>/` | `asistente_ia:imagen` | `imagen_a_diagrama` |

**intercambio_xmi**

| Ruta | Nombre | Caso de uso |
|---|---|---|
| `/xmi/exportar/<uuid:diagrama_id>/` | `intercambio_xmi:exportar` | `exportar_xmi` |
| `/xmi/exportar/<uuid:diagrama_id>/preview/` | `intercambio_xmi:preview` | `exportar_xmi` |
| `/xmi/importar/` | `intercambio_xmi:importar` | `importar_xmi` |

**generacion**

| Ruta | Nombre | Caso de uso |
|---|---|---|
| `/generacion/diagramas/<uuid:diagrama_id>/` | `generacion:panel_generacion` | `generar_backend` |
| `/generacion/diagramas/<uuid:diagrama_id>/preflight/` | `generacion:preflight` | `generar_backend` |
| `/generacion/diagramas/<uuid:diagrama_id>/backend.zip` | `generacion:descargar_backend` | `generar_backend` |
| `/generacion/diagramas/<uuid:diagrama_id>/fullstack.zip` | `generacion:descargar_fullstack` | `generar_backend` |
| `/generacion/diagramas/<uuid:diagrama_id>/tema-flutter/` | `generacion:guardar_tema_flutter` | `generar_movil` |
| `/generacion/diagramas/<uuid:diagrama_id>/flutter.zip` | `generacion:descargar_movil` | `generar_movil` |

**bitacora**

| Ruta | Nombre | Caso de uso |
|---|---|---|
| `/bitacora/` | `bitacora:sistema` | `consultar_bitacora` |
| `/bitacora/diagramas/<uuid:diagrama_id>/` | `bitacora:consultar` | `consultar_bitacora` |

---

## 6. Datos

### 6.1 Tablas
| App | Modelo | Tabla | Campos |
|---|---|---|---|
| `autenticacion` | `Usuario` | `autenticacion_usuario` | password, last_login, is_superuser, id, nombre, correo, is_active, is_staff, fecha_registro, groups, user_permissions |
| `diagramas` | `Diagrama` | `diagramas_diagrama` | id, slug, propietario, titulo, descripcion, lienzo, tema_flutter, revision, es_plantilla, eliminado, fecha_creacion, fecha_actualizacion |
| `diagramas` | `VersionDiagrama` | `diagramas_version` | id, diagrama, numero, nombre, descripcion, tipo, instantanea, hash_contenido, creado_por, fecha_creacion |
| `colaboracion` | `ColaboradorDiagrama` | `colaboracion_colaborador` | id, diagrama, usuario, rol, agregado_por, fecha_ingreso |
| `colaboracion` | `EnlaceCompartido` | `colaboracion_enlace` | id, diagrama, creado_por, token, etiqueta, tipo, rol_otorgado, activo, expira_en, max_usos, usos_actuales, fecha_creacion |
| `colaboracion` | `InvitacionColaboracion` | `colaboracion_invitacion` | id, diagrama, invitado_por, usuario_invitado, correo_destino, rol, token, estado, mensaje, expira_en, fecha_creacion, fecha_respuesta |
| `colaboracion` | `Notificacion` | `colaboracion_notificacion` | id, usuario, diagrama, tipo, titulo, cuerpo, enlace, leida, fecha_creacion |
| `colaboracion` | `SuscripcionPush` | `colaboracion_suscripcion_push` | id, usuario, endpoint, p256dh, auth, activa, fecha_creacion |
| `asistente_ia` | `MensajeAsistente` | `asistente_ia_mensaje` | id, diagrama, usuario, canal, propietario_canal, rol, contenido, motor, intencion, proactivo, fecha |
| `asistente_ia` | `SolicitudAccionIA` | `asistente_ia_solicitud` | id, diagrama, mensaje, solicitada_por, resuelta_por, acciones, riesgo, estado, fecha_creacion, fecha_resolucion |
| `asistente_ia` | `DocumentoConocimiento` | `asistente_ia_conocimiento` | id, clave, diagrama, titulo, contenido, embedding, embedding_motor, actualizado |
| `generacion` | `ArtefactoGenerado` | `generacion_artefacto` | id, diagrama, generado_por, tipo, canonical_hash, total_archivos, tamano_bytes, fecha_creacion |
| `bitacora` | `EventoBitacora` | `bitacora_evento` | id, diagrama, usuario, origen, accion, resumen, metadatos, fecha |

Todos los identificadores son UUID. Los borrados de diagramas son lógicos (`eliminado`).

### 6.2 El lienzo (JSONB, `esquema_version: 2`)
`Diagrama.lienzo` guarda el modelo UML completo:
- `clases`: con `tipo_elemento`, posición, tamaño, atributos, métodos con su especificación y `valores_enum`.
- `relaciones`: tipo, origen y destino, multiplicidades, roles y clase asociativa.
- `notas` y `metadatos`.

`Diagrama.revision` aumenta con cada guardado: es la base del control de concurrencia. `VersionDiagrama.instantanea` guarda copias completas con un hash de contenido.

### 6.3 Redis
| Uso | Dónde |
|---|---|
| Capa de Channels (salas por diagrama) | `config/settings/redis_channels.py` |
| Bloqueo por elemento con TTL | `colaboracion/infrastructure/bloqueos.py` |
| Intentos de acceso (caché de Django) | `autenticacion/infrastructure/intentos_acceso.py` |
| Bitácora en Streams (respaldo en PostgreSQL) | `bitacora/infrastructure/redis_streams.py` |

En pruebas y desarrollo sin Redis, todo funciona en memoria.

---

## 7. Tiempo real

| WebSocket | Consumer | Eventos |
|---|---|---|
| `ws/colaboracion/<diagrama_id>/` | `colaboracion/features/editar_tiempo_real/consumers.py` | **Recibe:** `CURSOR`, `LOCK_ELEMENT`, `UNLOCK_ELEMENT`. **Envía:** `PRESENCIA`, `CURSOR`, `ELEMENTO_BLOQUEADO`, `ELEMENTO_DESBLOQUEADO`, `BLOQUEO_RECHAZADO`, `DIAGRAMA_ACTUALIZADO`, `ERROR` |
| `ws/asistente-ia/<diagrama_id>/` | `asistente_ia/features/conversar_asistente/consumers.py` | Mensajes de equipo, consultas a la IA con streaming, cancelación y difusión de propuestas |

Concurrencia del lienzo (API de `disenar_lienzo`):
- `PUT` reemplaza el modelo completo y `PATCH` aplica operaciones por elemento (`crear_clase`, `mover_clase`…).
- Se envía la revisión esperada: si cambió, responde **409**. Si el elemento está bloqueado por otro usuario, responde **423**. Sin revisión, responde **400**.
- El cliente fusiona en tres vías (base, local y remoto) sin perder la edición local.
- Los permisos se revisan en HTTP y en el WebSocket: un externo recibe 403 o el cierre 4403, y un lector no puede guardar.

---

## 8. Inteligencia artificial

### 8.1 Dónde vive
| Qué | Dónde |
|---|---|
| Intenciones, tutor, motor de reglas y contexto UML | `asistente_ia/domain/reglas.py` |
| Contratos de la propuesta (`ResultadoIA`, acciones) | `asistente_ia/domain/contratos.py` |
| Validación y simulación atómica de acciones | `asistente_ia/domain/politica_acciones.py` |
| Puertos | `asistente_ia/domain/puertos.py` |
| Proveedores (Ollama, LM Studio, API compatible con OpenAI/Gemini, Gemini, reglas, streaming, embeddings) | `asistente_ia/infrastructure/proveedores/` |
| Voz (Whisper local, transcripción de la API) | `asistente_ia/infrastructure/voz/` |
| Visión (Ollama/multimodal y heurística) | `asistente_ia/infrastructure/vision/` |
| RAG (embeddings, pgvector opcional) | `asistente_ia/infrastructure/rag.py` |
| **Elección de proveedores y cadenas de respaldo** | **`asistente_ia/contenedor.py`** (el único que los importa) |
| Interfaz del asistente en el lienzo | `asistente_ia/templates/asistente_ia/panel_asistente.html` y `asistente_ia/static/asistente_ia/js/asistente_editor.js` |

### 8.2 Cadena de proveedores (`IA_PROVEEDOR`)
| Valor | Orden de intento |
|---|---|
| `ollama` | Ollama → API compatible con OpenAI → Gemini → reglas |
| `lm_studio` | LM Studio → Ollama → API compatible con OpenAI → Gemini → reglas |
| `openai_compatible` | API compatible con OpenAI → Gemini → Ollama → reglas |
| `gemini` | Gemini (rotación de claves y modelos ante 429) → API compatible → Ollama → reglas |
| `auto` | Ollama → LM Studio → API compatible → Gemini → reglas |
| `reglas` | Solo el motor de reglas (sin red) |

Si no se define, se usa `openai_compatible` cuando hay `AI_API_KEY` y `AI_BASE_URL`; si no, `reglas`. La voz intenta Whisper y luego la transcripción de la API. La visión intenta el modelo multimodal y luego la heurística.

### 8.3 Flujo de una instrucción
1. **Entrada:** el usuario escribe, dicta o sube una foto en el panel del asistente. El chat de equipo no llama a la IA; se usa `@IA` o el botón.
2. **Voz:** si es audio, se transcribe.
3. **Contexto:** el dominio sanea el texto, detecta intenciones y arma el contexto UML (y el RAG).
4. **Respuesta:** si el motor de reglas resuelve el caso, responde sin red. Si no, el proveedor responde en streaming y entrega un JSON que debe cumplir `ResultadoIA`.
5. **Validación:** `politica_acciones` valida y **simula** todas las acciones juntas. Si una falla, no se propone nada (todo o nada).
6. **Confirmación:** el usuario confirma (`confirmar_acciones`) y los cambios se aplican con `diagramas.api.aplicar_cambios`, que emite la señal. El cambio se difunde por WebSocket y queda en la bitácora.

**Regla:** la IA **propone** y el sistema **decide**; nada se aplica sin confirmación.

### 8.4 IA local en la PC (`Mesa Examinadora\Proyecto_Parciales\ia-local`)
Está **fuera del repositorio**, igual que PostgreSQL. Los scripts:

| Script | Para qué |
|---|---|
| `instalar-modelos.ps1` | Descarga los modelos de `modelos.txt` una sola vez |
| `ia-encender.ps1` | Enciende Ollama, que solo escucha en `127.0.0.1:11434`, y precarga el modelo principal |
| `ia-estado.ps1` | Muestra el modelo cargado y el uso de la GPU |
| `ia-apagar.ps1` | Libera la GPU y apaga Ollama |

Modelos (GPU de 4 GB): `qwen2.5-coder:3b` (lenguaje), `qwen3-vl:2b` (visión) y `nomic-embed-text` (embeddings). Los modelos de 7B no entran en 4 GB.

### 8.5 Celular
- El celular **habla solo con Django**, nunca directo con Ollama.
- Por USB: `adb reverse tcp:8000 tcp:8000`.
- La app Flutter generada consume su propio backend Spring Boot: `adb reverse tcp:8080 tcp:8080`.

---

## 9. Configuración (`.env`)

`.env` está fuera de git. La plantilla es `.env.example`. Variables que lee `config/settings`:

| Grupo | Variables |
|---|---|
| Django | `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `DJANGO_USAR_HTTPS` |
| Base de datos | `DATABASE_URL` (PostgreSQL con `sslmode=require`; sin ella, `settings.dev` usa SQLite) |
| Redis | `REDIS_URL`, `REDIS_ENABLED`, `REDIS_KEY_PREFIX`, `REDIS_CHANGE_LOG_MAXLEN`, `BLOQUEO_TTL_SEGUNDOS` |
| IA (nube / compatible con OpenAI) | `IA_PROVEEDOR`, `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL`, `AI_FALLBACK_MODELS`, `AI_VISION_MODEL`, `AI_TRANSCRIPTION_MODEL`, `AI_EMBEDDING_MODEL`, `AI_TIMEOUT`, `AI_MAX_TOKENS`, `GEMINI_API_KEY`, `GEMINI_API_KEYS` |
| IA local | `OLLAMA_BASE_URL`, `OLLAMA_MODELO`, `OLLAMA_MODELO_VISION`, `OLLAMA_MODELOS_VISION_RESPALDO`, `OLLAMA_MODELO_EMBEDDING`, `OLLAMA_VISION_*`, `IA_VISION_MAX_PX`, `IA_VISION_MODO`, `LM_STUDIO_BASE_URL`, `LM_STUDIO_MODELO`, `WHISPER_URL`, `WHISPER_MODELO`, `WHISPER_IDIOMA` |
| Asistente | `IA_PROACTIVA_ACTIVA`, `IA_PROACTIVA_MIN_CAMBIOS`, `IA_PROACTIVA_COOLDOWN_SEGUNDOS`, `IA_TIMEOUT_SEGUNDOS`, `PGVECTOR_ENABLED` |
| Notificaciones push | `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `VAPID_SUBJECT` |
| Ficha QR | `PROYECTO_DEMO_URL`, `PROYECTO_REPOSITORIO_URL`, `PROYECTO_DOCUMENTACION_URL`, `PROYECTO_APK_URL` |

Ambientes (`DJANGO_SETTINGS_MODULE`):
| Ambiente | Comportamiento |
|---|---|
| `settings.dev` | `DEBUG`; usa `DATABASE_URL` si existe, si no SQLite; caché y canales en memoria; correo en consola |
| `settings.prod` | Exige `SECRET_KEY` y `ALLOWED_HOSTS`; PostgreSQL con TLS; Redis; HTTPS, HSTS y cookies seguras |
| `settings.test` | SQLite en memoria, sin Redis ni proveedores externos; IA en `reglas`. **Las pruebas nunca tocan la VM** |

---

## 10. Cómo ejecutar

### 10.1 Primera vez (Windows)
```powershell
cd "D:\Uagrm\2 - 2026\Ingenieria de Software I\Mesa Examinadora\Proyecto_Parciales\Proyecto"
py -3.12 -m venv venv
.\venv\Scripts\python.exe -m pip install -e ".[dev]"
Copy-Item .env.example .env        # completar DJANGO_SECRET_KEY, DATABASE_URL, REDIS_URL...
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py createsuperuser
```

### 10.2 Día a día
```powershell
# Terminal 1 (opcional): IA local
cd "..\ia-local"; .\ia-encender.ps1

# Terminal 2: el sistema (HTTP + WebSocket)
.\venv\Scripts\daphne.exe -b 127.0.0.1 -p 8000 diagramador.config.asgi:application
#   o, solo para desarrollo:  .\venv\Scripts\python.exe manage.py runserver
```
Abre `http://127.0.0.1:8000/`. Sin la IA encendida, el asistente usa Gemini (si hay clave) o el motor de reglas.

---

## 11. Infraestructura (VM de AWS)

| Elemento | Estado |
|---|---|
| VM | Ubuntu 26.04 · 2 vCPU · **908 MB de RAM** + 2 GB de swap · IP `3.137.160.245` |
| Servicios | nginx, PostgreSQL 18 y Redis. Se quitaron MongoDB, MinIO y los proyectos anteriores |
| Base | `diagramador`, usuario `diagramador`, acceso remoto solo con SSL (`hostssl`) |
| Uso | **Laboratorio**: la misma base sirve para desarrollo y producción; la PC se conecta directo con los datos de `.env` |
| Despliegue | `deploy/systemd/diagramador.service` (Daphne en `127.0.0.1:8001`) y `deploy/nginx/diagramador.conf` (estáticos en `/opt/diagramador/Proyecto/staticfiles/`, proxy y WebSocket) |

**Seguridad:** PostgreSQL y Redis están expuestos a internet y solo los protegen sus contraseñas. Para producción real hay que:
- restringir los puertos 5432 y 6379 en el grupo de seguridad a la IP del equipo, o usar un túnel SSH;
- no compartir nunca `.env` ni la clave `.pem`.

La VM **no puede correr la IA local**: no le alcanza la RAM.

Pasos para publicar (cuando exista el repositorio remoto):
1. Clonar en `/opt/diagramador/Proyecto` y crear el `venv`.
2. Crear `.env` con `settings.prod`.
3. Ejecutar `migrate` y `collectstatic`.
4. Instalar el servicio systemd y el sitio de nginx.
5. Configurar un dominio y certbot. **El micrófono del navegador exige HTTPS.**

---

## 12. Calidad y verificación

### 12.1 Comandos (todos deben quedar en verde)
```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run --settings=diagramador.config.settings.test
.\venv\Scripts\ruff.exe check src tests
.\venv\Scripts\lint-imports.exe
.\venv\Scripts\python.exe -m pytest -q                      # Python (settings.test)
node --test src\diagramador\diagramas\tests\*.test.cjs       # editor del lienzo
```
O todo junto: `.\deploy\verificar_entrega.ps1`. Opciones:
- `-IntegracionGenerada`: compila y prueba el backend generado con Maven y JDK 17.
- `-Flutter` y `-APK`: generan, analizan y compilan la app.

### 12.2 Resultado de la revisión del 17-12-2026
Entorno: Python 3.12.16 y Django 6.1.4 (como el `venv` de Windows), JDK 17 y Maven 3.9.9.

| Comprobación | Resultado |
|---|---|
| `manage.py check` | ✅ Sin problemas |
| `check --deploy` con `settings.prod` | ✅ Carga. Solo dos avisos opcionales de HSTS (subdominios y preload) |
| `makemigrations --check` | ✅ Sin cambios pendientes |
| `ruff check .` | ✅ Limpio |
| `lint-imports` | ✅ 13 de 13 contratos (incluido el de capas entre apps) |
| `pytest` | ✅ 149 aprobadas, 5 omitidas (integraciones optativas y conexiones a la VM) |
| Pruebas Node del editor | ✅ 38 de 38 |
| Backend generado (Maven) | ✅ Compila, arranca y pasa CRUD y `/api/sync` (`RUN_GENERATED_INTEGRATION=1`) |
| Recorrido funcional de punta a punta | ✅ 68 de 68 comprobaciones |
| Navegador real (Chromium) | ✅ El lienzo carga con sus clases; el editor y el panel del asistente funcionan; el chat responde con una propuesta; sin errores de JavaScript |

**Recorrido funcional:** cuatro usuarios (propietario, editor, lector y externo) y RF01–RF39. Cubre:
- Los puertos registrados.
- Registro, inicio y cierre de sesión.
- Crear un diagrama con invitados y enlace QR.
- Invitaciones, permisos 403/404, revisión 400/409 y bloqueo por WebSocket 423.
- Versiones, SVG y XMI de ida y vuelta, con XXE rechazado.
- Crear desde texto y desde foto.
- Propuesta y confirmación de la IA, y «¿qué hizo cada uno?».
- Bitácora, panel, preflight y los tres ZIP.
- Cambio de rol, retiro y eliminación.

**No verificado en esta revisión** (requiere servicios o dispositivos reales):
- App Flutter compilada en un celular.
- Gemini, Ollama, Whisper y visión reales.
- Enterprise Architect.
- Dos usuarios en navegadores distintos.
- pgvector en la VM.

### 12.3 Pruebas opcionales
| Variable | Qué activa |
|---|---|
| `RUN_EXTERNAL_PROBES=1` | `SELECT` en PostgreSQL y `PING` en Redis de la VM (solo lectura) |
| `RUN_PGVECTOR_PROBE=1` | Consulta a pgvector ya migrado |
| `RUN_GENERATED_INTEGRATION=1` | Compila con Maven el backend generado, lo arranca y prueba CRUD y `/api/sync` |
| `RUN_GENERATED_FLUTTER=1`, `RUN_GENERATED_APK=1` | `flutter create/analyze/test` y APK de depuración |

---

## 13. Forma de trabajo
- **Antes de programar**, lee esta documentación y [`AGENTS.md`](../AGENTS.md). Cada cosa tiene **un solo lugar** (§3).
- **Caso de uso nuevo** → nueva carpeta en `features/<caso>/` de la app que corresponde. **Regla nueva** → `domain/`. **Algo externo** → un puerto en `domain/puertos.py` y un adaptador en `infrastructure/`.
- **Commits pequeños** por caso de uso: `feat(diagramas): versionar_diagrama — comparar`.
- **Decisión de arquitectura** → un ADR en `docs/decisiones/` (plantilla ADR-000).
- **Cada sesión de trabajo** → una entrada corta en [`docs/bitacora.md`](bitacora.md).
- **Seguridad:**
  - Ningún secreto en código, documentación ni commits.
  - Las pruebas solo con `settings.test`.
  - `migrate` sobre la VM solo con migraciones revisadas.
  - No borrar datos sin confirmación.

---

## 14. Pendientes y deuda técnica

**Verificaciones reales pendientes:**
- Flutter compilado en un celular (voz sin conexión y sincronización).
- Proveedores de IA reales: Gemini, Ollama, Whisper y visión.
- Abrir un XMI exportado en Enterprise Architect.
- Dos usuarios a la vez en el navegador.
- pgvector en la VM.

**Funcionales:**
- RF08: avisar cuando ya existe una relación entre las mismas clases.
- RF10: convertir las reglas de negocio de los métodos en código del servicio generado.
- RF23: ampliar las frases que entiende el motor de reglas.

**Infraestructura:**
- Repositorio remoto (GitHub privado).
- Despliegue con dominio y HTTPS.
- Cerrar los puertos 5432 y 6379.
- Respaldos de la base.

**Deuda técnica (archivos grandes que conviene dividir en módulos):**

| Archivo | Líneas |
|---|---|
| `diagramas/static/diagramas/lienzo/editor_uml.js` | 1836 |
| `inicio/static/css/global.css` | 1357 |
| `diagramas/static/diagramas/css/lienzo.css` | 1005 |
| `diagramas/domain/reglas.py` | 823 |
| `diagramas/templates/diagramas/lienzo.html` | 822 |
| `intercambio_xmi/infrastructure/xml_lxml.py` | 737 |
| `asistente_ia/domain/reglas.py` | 728 |
| `diagramas/domain/modelo_uml.py` | 703 |

En un archivo grande, dividir significa separar por responsabilidad: por ejemplo, el editor en geometría, selección, historial y guardado.

---

## 15. Decisiones de arquitectura (ADR)
Índice completo en [`docs/decisiones/README.md`](decisiones/README.md). Las más importantes para entender el código:
- **ADR-001:** plantilla única de app.
- **ADR-004:** datos en PostgreSQL y Redis.
- **ADR-005:** IA detrás de puertos.
- **ADR-006:** comunicación por `api.py` y señales.
- **ADR-007:** lienzo SVG con Alpine.
- **ADR-008:** revisiones y sincronización sin conexión.
- **ADR-010/011:** propuestas atómicas y streaming de la IA.
- **ADR-017:** capas entre apps y puertos registrados.

Historial de documentos anteriores, solo como referencia: `docs/_archivo/`.


## 16. PAQ-08 — Cliente móvil de seguimiento
El cliente Flutter vive en `../app_movil` (no confundir con Flutter generado por PAQ-06). La API de Django Ninja está montada en `/api/movil/v1` y se documenta en `/api/movil/v1/docs`; la capa `movil` solo consume API públicas de las apps inferiores. El contrato móvil actualizado y la matriz de reutilización están en `../app_movil/DOCUMENTACION.md` y `../app_movil/MIGRACION_PARCIALSW.md`. Se añadieron rutas de salud, comparación de versiones y cambio de contraseña, detalle con equipo y modelo UML; los reintentos del chat se registran por identificador local. No se ejecutaron migraciones sobre la VM. Véase ADR-018.
