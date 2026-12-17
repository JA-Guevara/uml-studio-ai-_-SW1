# Plan Interfaz v2 — plan de trabajo multiagente

Maqueta de referencia: `docs/interfaz-v2/maqueta.html` (también publicada: https://claude.ai/artifact/VFa5DynkfoaAW6JHNgopTC).

Versión 2.0 · 2026-10-13 · Alcance: Inicio con barra de navegación (visitante y con sesión), Iniciar sesión y Crear cuenta con formularios dinámicos

Stack: Django 6.1 · plantillas + HTMX 2.0.4 + Alpine.js 3.14.9 servidos desde static/vendor · fuentes Manrope y JetBrains Mono locales · sin SPA ni npm

Rutas de código relativas a `Proyecto/src/diagramador/`. Fuente: Revisión del código en main (36 pruebas en verde), render real de /, /autenticacion/login/ y /autenticacion/registro/, stack 14.1 (HTMX + Alpine) y pantallas 13.6.

> Regla de oro: cada archivo tiene **un solo dueño**. Si necesitas cambiar un archivo que no es tuyo, anótalo en `docs/bitacora-agentes.md` y avisa al dueño.

## 1. Diagnóstico del proyecto

| Estado | Hallazgo | Detalle |
|---|---|---|
| OK | La lógica funciona | Registro, login con bloqueo y logout por POST están completos. Volví a correr las 36 pruebas del módulo y pasan. El backend no se toca en este plan, salvo un endpoint de validación. |
| OK | El CSS sí carga | Renderé las páginas reales: global.css y autenticacion.css se aplican. El problema no es de configuración de estáticos, es de diseño. |
| BLOQUEANTE | Interfaz mínima | Fuente del sistema, sin marca ni íconos, navbar con un solo enlace y dos botones, inicio de tres líneas y tarjeta de login sin jerarquía. El plan v1 pidió «lo justo» y los agentes cumplieron eso al pie de la letra. |
| BLOQUEANTE | Nada dinámico | global.js está vacío y HTMX y Alpine (definidos en el stack 14.1) no están instalados. No hay mostrar contraseña, aviso de Bloq Mayús, medidor de seguridad, validación en vivo ni estado de carga al enviar. |
| REVISAR | Navegación incompleta | Sin enlace activo, sin menú móvil, sin menú de usuario. Cerrar sesión es un botón suelto en la barra. |
| REVISAR | Accesibilidad parcial | Los errores no se asocian al input con aria-describedby, no hay enlace «Saltar al contenido» ni modo oscuro. |
| NOTA | Sin dependencias externas en ejecución | HTMX, Alpine y las fuentes se guardan en static/vendor: el día del examen funciona aunque falle un CDN. |

## 2. Agentes

| Agente | Rol | Rama |
|---|---|---|
| **A5 Sistema visual** | Bibliotecas locales, tokens, base.html, íconos, toasts y layout de acceso. Abre la ola. | `feat/v2-a5-sistema` |
| **A7 Inicio y navegación** | Barra de navegación, menú de usuario y móvil, página de inicio para visitante y con sesión. | `feat/v2-a7-inicio` |
| **A8 Pantallas de acceso** | Login y registro con componentes de campo, contraseña, fortaleza y botón con carga. | `feat/v2-a8-acceso` |
| **A3 Validación en vivo** | Endpoint HTMX que valida nombre y correo del registro mientras se escribe. | `feat/v2-a3-validacion` |
| **A6 QA visual** | Une ramas, compara con la maqueta, accesibilidad, sin JS y capturas para la documentación. | `main` |

## 3. Olas de trabajo

### Ola 0 · Sistema visual

- Agentes: A5 Sistema visual
- Tareas: V0.1, V0.2, V0.3
- Resultado: Bibliotecas locales, tokens y componentes base listos; todas las páginas ya heredan la fuente y los colores.

### Ola 1 · Pantallas en paralelo

- Agentes: A7 Inicio y navegación, A8 Pantallas de acceso, A3 Validación en vivo
- Tareas: V1.1, V1.2, V1.3, V2.1, V2.2, V3.1
- Resultado: Inicio con navegación, login y registro iguales a la maqueta, con validación en vivo.

### Ola 2 · Revisión visual

- Agentes: A6 QA visual
- Tareas: V4.1, V4.2
- Resultado: Todo en main, 36 + nuevas pruebas en verde, capturas y documentación de interfaz.

```mermaid
flowchart LR
  V0_1["V0.1 Bibliotecas y fuentes locales\nA5"]
  V0_2["V0.2 Tokens, base.html, íconos y toasts\nA5"]
  V0_3["V0.3 Layout de acceso\nA5"]
  V1_1["V1.1 Barra de navegación y menú de usuario\nA7"]
  V1_2["V1.2 Página de inicio (visitante y con sesión)\nA7"]
  V1_3["V1.3 Pruebas de inicio\nA7"]
  V2_1["V2.1 Componentes de formulario\nA8"]
  V2_2["V2.2 Pantallas de login y registro\nA8"]
  V3_1["V3.1 Endpoint de validación en vivo\nA3"]
  V4_1["V4.1 Unir y verificar\nA6"]
  V4_2["V4.2 Capturas y documentación\nA6"]
  V0_1 --> V0_2
  V0_2 --> V0_3
  V0_2 --> V1_1
  V1_1 --> V1_2
  V1_2 --> V1_3
  V0_2 --> V2_1
  V2_1 --> V2_2
  V0_3 --> V2_2
  V0_2 --> V3_1
  V1_3 --> V4_1
  V2_2 --> V4_1
  V3_1 --> V4_1
  V4_1 --> V4_2
```

## 4. Contratos (no cambiar sin acuerdo)

Permiten que los agentes trabajen en paralelo sin esperar el código de otros.

### 4.1 Rutas

| Nombre | Ruta | Métodos | Vista |
|---|---|---|---|
| `inicio:inicio` | `/` | GET | `mostrar_inicio (visitante o con sesión)` |
| `autenticacion:iniciar_sesion` | `/autenticacion/login/` | GET, POST | `AutenticacionView (sin cambios)` |
| `autenticacion:registrar_usuario` | `/autenticacion/registro/` | GET, POST | `RegistroView (sin cambios)` |
| `autenticacion:validar_campo_registro` | `/autenticacion/registro/validar/<campo>/` | POST (HTMX) | `ValidarCampoRegistroView · campo ∈ {nombre, correo}` |
| `autenticacion:cerrar_sesion` | `/autenticacion/logout/` | POST | `CerrarSesionView (sin cambios)` |

### 4.2 Plantillas y contexto

| Plantilla | Contexto |
|---|---|
| `base.html` | `bloques: title · body_clase · head_extra · content · pie · scripts` |
| `layouts/acceso.html` | `extends base · bloques: panel_titulo · panel_puntos · panel_extra · tarjeta` |
| `components/icono.html` | `with nombre='correo' clase='icono--sm'` |
| `components/campo.html` | `with campo=form.correo icono='correo' validar_url=… (opcional)` |
| `components/campo_password.html` | `with campo=form.password fortaleza=True|False` |
| `components/boton_enviar.html` | `with texto='Iniciar sesión' texto_enviando='Entrando…'` |
| `components/menu_usuario.html` | `usa user.nombre, user.correo e iniciales (filtro iniciales)` |
| `inicio/inicio.html` | `funciones: list[dict(icono, titulo, texto, cus)] · pasos: list[dict(titulo, texto)]` |
| `autenticacion/parciales/feedback_campo.html` | `errores: list[str] · ok: str | None (respuesta de HTMX)` |

### 4.3 Mensajes (texto exacto)

| Clave | Tipo | Texto |
|---|---|---|
| registro_ok | toast success | Cuenta creada. Ya puedes iniciar sesión. |
| logout | toast info | Sesión cerrada. |
| credenciales | alerta error | Correo o contraseña incorrectos. |
| bloqueo | alerta aviso | Demasiados intentos fallidos. Vuelve a intentarlo en 15 minutos. |
| correo_existente | feedback error (HTMX y POST) | Ese correo ya está registrado. ¿Quieres iniciar sesión? |
| correo_disponible | feedback ok (HTMX) | Correo disponible |
| no_coinciden | feedback error (Alpine y POST) | Las contraseñas no coinciden. |
| mayus | aviso | Bloq Mayús está activado |

### 4.4 Firmas públicas

- `Orden de scripts en base.html (todos con defer): vendor/htmx/htmx.min.js → js/global.js → inicio/js/navegacion.js → {% block scripts %} → vendor/alpinejs/alpine.min.js (SIEMPRE el último)`
- `<body hx-headers='{"X-CSRFToken": "{{ csrf_token }}"}'> para que HTMX envíe el token`
- `Alpine.data('toast') · Alpine.data('formularioEnvio')  → js/global.js`
- `Alpine.data('menuNavegacion') · Alpine.data('menuUsuario')  → inicio/js/navegacion.js`
- `Alpine.data('campoPassword') · Alpine.data('fortalezaPassword') · Alpine.data('coincidenciaPassword')  → autenticacion/js/acceso.js`
- `Los componentes Alpine escuchan @input y @keyup en el contenedor: NO se agregan atributos x-* a los widgets de Django`
- `HTMX en el contenedor de feedback: hx-post · hx-trigger="input changed delay:500ms from:#id_correo, blur from:#id_correo" · hx-include="closest form" · hx-swap="innerHTML"`
- `ValidarCampoRegistroView.post(request, campo: str) -> HttpResponse  (200 parcial · 404 campo no permitido)`
- `Filtro de plantilla: {{ user.nombre|iniciales }} -> 'AP'  (inicio/templatetags/interfaz.py)`
- `Tokens: --color-* · --sombra-1/2 · --radio · --fuente · --puntos  (nombres exactos de la maqueta)`

## 5. Vista por vista

### Inicio · Inicio con barra de navegación — `/` (A7 Inicio y navegación)

| Capa | Clase del análisis | Código | Archivo |
|---|---|---|---|
| Plantilla | inicio/inicio.html | Héroe, funciones, cómo funciona, llamado y pie · variante con sesión | `inicio/templates/inicio/inicio.html` |
| Componentes | navbar · menu_usuario · logo | ilustracion_uml · pie · icono | `inicio/templates/components/` |
| Estilos | navegacion.css + inicio.css | .navbar · .heroe · .lienzo · .funciones · .pasos · .bienvenida | `inicio/static/inicio/css/` |
| Comportamiento | navegacion.js | menuNavegacion (móvil) · menuUsuario (desplegable) | `inicio/static/inicio/js/navegacion.js` |

**Flujo principal**

1. **Visitante** → `GET /` — mostrar_inicio arma funciones y pasos y renderiza la variante visitante
2. **navbar.html** → `aria-current="page"` — Marca el enlace activo con request.resolver_match.url_name
3. **Visitante** → `Clic en Funciones / Cómo funciona` — Desplazamiento a #funciones y #como-funciona
4. **Visitante < 860 px** → `Clic en ☰` — menuNavegacion abre el panel; Escape o clic en un enlace lo cierra
5. **Visitante** → `Crear cuenta gratis` — Ir a autenticacion:registrar_usuario
6. **Diagramador** → `GET / con sesión` — Variante «Hola, {nombre}» con atajos marcados como Pronto y estado vacío
7. **Diagramador** → `Clic en el avatar` — menuUsuario despliega nombre, correo, Mi perfil (Pronto) y Cerrar sesión (form POST)

**Flujos alternativos**

- Sin JavaScript: el menú móvil se muestra abierto con <noscript> y el menú de usuario se reemplaza por el form de cerrar sesión visible.
- Tema oscuro: los tokens cambian con prefers-color-scheme; nada usa colores fijos.
- Movimiento reducido: sin transiciones ni animación del lienzo.
- Mis diagramas, Nuevo diagrama e Importar XMI aparecen deshabilitados con «Pronto» hasta que exista PAQ-02.

### CU02 · Iniciar sesión — `/autenticacion/login/` (A8 Pantallas de acceso)

| Capa | Clase del análisis | Código | Archivo |
|---|---|---|---|
| Plantilla | autenticacion/login.html | extends layouts/acceso.html · panel de marca + tarjeta | `autenticacion/templates/autenticacion/login.html` |
| Componentes | campo · campo_password · boton_enviar | errores_formulario como alerta | `inicio/templates/components/` |
| Estilos | autenticacion.css | .acceso · .acceso__panel · .tarjeta-acceso | `autenticacion/static/autenticacion/css/autenticacion.css` |
| Comportamiento | acceso.js + global.js | campoPassword (ojo, Bloq Mayús) · formularioEnvio (spinner) | `autenticacion/static/autenticacion/js/acceso.js` |

**Flujo principal**

1. **Visitante** → `GET /autenticacion/login/` — Pantalla dividida: panel oscuro de marca a la izquierda, tarjeta a la derecha; foco en Correo
2. **Visitante** → `Escribe la contraseña` — campoPassword muestra «Bloq Mayús está activado» si corresponde
3. **Visitante** → `Clic en el ojo` — Alterna type=password/text y aria-pressed; el foco vuelve al input
4. **Visitante** → `Enviar` — formularioEnvio deshabilita el botón, muestra spinner y «Entrando…»; el form se envía normal (sin HTMX)
5. **AutenticacionView** → `302` — Toast «Hola de nuevo» no es necesario: llega a Inicio con su nombre en la barra

**Flujos alternativos**

- 3a · Credenciales incorrectas: alerta roja role=alert arriba del form con el texto de contrato; el correo se conserva.
- 3b · Bloqueo (429): alerta ámbar con ícono de reloj y el texto de contrato.
- Llega desde Crear cuenta: toast verde «Cuenta creada. Ya puedes iniciar sesión.» que se cierra a los 6 s o con la ✕.
- < 900 px: el panel de marca se reduce a una franja con el título; la tarjeta ocupa el ancho.

### CU01 · Crear cuenta — `/autenticacion/registro/` (A8 + A3)

| Capa | Clase del análisis | Código | Archivo |
|---|---|---|---|
| Plantilla | autenticacion/registro.html | extends layouts/acceso.html · 4 campos | `autenticacion/templates/autenticacion/registro.html` |
| Componentes | campo (con validar_url) · campo_password (fortaleza) | feedback_campo.html (parcial HTMX) | `autenticacion/templates/autenticacion/parciales/` |
| Estilos | global.css | .campo--ok · .campo--error · .fortaleza · .reglas | `inicio/static/css/global.css` |
| Comportamiento | HTMX + acceso.js | ValidarCampoRegistroView · fortalezaPassword · coincidenciaPassword | `features/registrar_usuario/views.py` |

**Flujo principal**

1. **Visitante** → `Escribe el nombre` — 500 ms después HTMX hace POST a validar/nombre/ y pinta ✓ o el error de dominio
2. **Visitante** → `Escribe el correo` — HTMX POST a validar/correo/ → «Correo disponible» o «Ese correo ya está registrado. ¿Quieres iniciar sesión?»
3. **Visitante** → `Escribe la contraseña` — fortalezaPassword pinta 4 barras y la lista de reglas (informativo; decide el servidor)
4. **Visitante** → `Escribe la confirmación` — coincidenciaPassword muestra «Coinciden» o «Las contraseñas no coinciden.» al instante
5. **Visitante** → `Enviar` — formularioEnvio: spinner y «Creando cuenta…»; POST normal a RegistroView
6. **RegistroView** → `302 a login` — Toast verde con el mensaje de contrato

**Flujos alternativos**

- Errores del servidor tras el POST: se pintan en los mismos contenedores de feedback, con campo--error y aria-invalid.
- Sin JavaScript: no hay validación en vivo ni medidor; el POST normal valida todo igual que hoy.
- Las contraseñas nunca viajan a validar/: hx-include usa la lista de campos nombre y correo, no el form completo.
- Usuario con sesión que abre /registro/: sigue redirigiendo (sin cambios).

## 6. Archivo por archivo

### 6.1 Sistema visual · A5 Sistema visual

#### `inicio/static/vendor/`

Capa: Estáticos · Acción: crear · Traza: Stack 14.1

- **htmx/htmx.min.js** _biblioteca_ — htmx 2.0.4 descargado de cdnjs.cloudflare.com/ajax/libs/htmx/2.0.4/htmx.min.js
- **alpinejs/alpine.min.js** _biblioteca_ — Alpine 3.14.9 descargado de cdnjs.cloudflare.com/ajax/libs/alpinejs/3.14.9/cdn.min.js
- **fuentes/manrope.woff2 · fuentes/jetbrains-mono.woff2** _fuentes_ — Variables (latin) de @fontsource-variable 5.2.5 en cdn.jsdelivr.net.
- **LICENCIAS.md** _texto_ — Versión, origen y licencia de cada archivo (BSD-0/MIT/OFL).

> Nunca se cargan desde CDN en producción: todo sale de /static/.

#### `inicio/static/css/global.css`

Capa: Estilos · Acción: reescribir · Traza: RNF05

- **@font-face Manrope / JetBrains Mono** _fuentes_ — src: url('../vendor/fuentes/…woff2') format('woff2'); font-display: swap; font-weight 200 800.
- **1. Tokens** _variables CSS_ — Copiar tal cual el bloque «global.css · 1. Tokens» de la maqueta: claro en :root, oscuro con prefers-color-scheme y [data-theme].
- **2. Base** _reglas_ — Reset, body, encabezados, :focus-visible, [x-cloak], .contenedor, .saltar, .icono, .etiqueta, .visualmente-oculto.
- **3. Botones** _componentes_ — .boton · --secundario · --fantasma · --bloque · --grande · [disabled] · .spinner.
- **4. Campos** _componentes_ — .campo · __etiqueta · __control · __ojo · __estado · __feedback · __error · __ok · __aviso · --ok · --error · .fortaleza[data-nivel] · .reglas. (doc: RegistroUI · LoginUI)
- **5. Alertas y toasts** _componentes_ — .alerta--error · .alerta--aviso · .toasts · .toast--success/error/info/warning. (doc: mensajes)

> Los selectores y valores están en la maqueta: copiar, no reinventar.

#### `inicio/static/inicio/img/iconos.svg`

Capa: Estáticos · Acción: crear · Traza: —

- **Sprite con 24 <symbol>** _SVG_ — Ids: i-correo, i-candado, i-ojo, i-ojo-no, i-usuario, i-check, i-circulo, i-alerta, i-reloj, i-menu, i-cerrar, i-abajo, i-salir, i-mas, i-flecha, i-clases, i-equipo, i-chispa, i-intercambio, i-servidor, i-movil, i-subir, i-diagrama, i-sol. Trazo 2, sin relleno, viewBox 0 0 24 24.

> Copiar los <symbol> del inicio del body de la maqueta.

#### `inicio/templates/components/icono.html`

Capa: Componente · Acción: crear · Traza: —

- **icono.html** _include_ — <svg class="icono {{ clase }}" aria-hidden="true" focusable="false"><use href="{% static 'inicio/img/iconos.svg' %}#i-{{ nombre }}"></use></svg>

#### `inicio/templates/base.html`

Capa: Plantilla · Acción: reescribir · Traza: Carcasa

- **base.html** _plantilla_ — Esqueleto común de todas las páginas.
  - `<html lang="es"> · <meta name="color-scheme" content="light dark">` — Idioma y soporte de tema oscuro.
  - `<link rel="preload" as="font" href="…manrope.woff2" crossorigin>` — Evita el salto de fuente.
  - `<link> global.css · inicio/css/navegacion.css · {% block head_extra %}` — Estilos en orden de capa.
  - `<body class="{% block body_clase %}{% endblock %}" hx-headers='{"X-CSRFToken": "{{ csrf_token }}"}'>` — CSRF para HTMX.
  - `<a class="saltar" href="#contenido">Saltar al contenido</a>` — Accesibilidad de teclado.
  - `{% include 'components/navbar.html' %} · {% include 'components/mensajes.html' %}` — Barra y toasts en todas las páginas.
  - `<main id="contenido">{% block content %}{% endblock %}</main> · {% block pie %}{% endblock %}` — Contenido y pie opcional.
  - `scripts con defer en el orden de contrato; alpine.min.js último` — Alpine registra los componentes en alpine:init.

> Se mantiene el nombre del bloque content: las plantillas actuales lo usan.

#### `inicio/templates/components/mensajes.html`

Capa: Componente · Acción: reescribir · Traza: mensaje de éxito()

- **Toasts** _include_ — <div class="toasts" aria-live="polite"> con un .toast.toast--{{ message.tags }} por mensaje, x-data="toast()" x-show="visible" y botón Cerrar aviso. Sin JS se ven fijos.

> Mantiene el texto exacto del mensaje (las pruebas lo buscan).

#### `inicio/templates/layouts/acceso.html`

Capa: Plantilla · Acción: crear · Traza: 13.6

- **layouts/acceso.html** _plantilla base_ — extends base.html; head_extra carga autenticacion/css/autenticacion.css; scripts carga autenticacion/js/acceso.js.
  - `<div class="acceso"><aside class="acceso__panel">` — {% block panel_titulo %} · {% block panel_puntos %} · {% block panel_extra %}
  - `<div class="acceso__lado"><section class="tarjeta-acceso">` — {% block tarjeta %}

> Vive en inicio porque es carcasa; las páginas de acceso son de A8.

#### `inicio/static/js/global.js`

Capa: Comportamiento · Acción: escribir · Traza: —

- **Alpine.data('toast')** _componente Alpine_ — Aviso que se cierra solo.
  - `visible: true` — Estado.
  - `init()` — setTimeout 6000 ms → visible = false (no si prefers-reduced-motion… igual se cierra).
- **Alpine.data('formularioEnvio')** _componente Alpine_ — Estado de carga del botón.
  - `enviando: false` — Estado.
  - `@submit="enviando = true" (en el <form>)` — Sin preventDefault: el POST sigue normal; el botón queda disabled con spinner.
  - `window.addEventListener('pageshow', …)` — Si el usuario vuelve con Atrás, reinicia enviando = false.
- **htmx:responseError** _listener_ — Si falla la validación en vivo, no muestra nada y deja que el POST normal valide.

> Todo dentro de document.addEventListener('alpine:init', …).

### 6.2 Inicio y navegación · A7 Inicio y navegación

#### `inicio/templates/components/navbar.html`

Capa: Componente · Acción: reescribir · Traza: Navegación

- **navbar.html** _include_ — <header class="navbar" x-data="menuNavegacion()" @keydown.escape.window="cerrar()">
  - `{% include 'components/logo.html' %}` — Marca con enlace a inicio:inicio.
  - `<nav class="navbar__enlaces" aria-label="Principal">` — Visitante: Inicio, Funciones, Cómo funciona. Con sesión: Inicio, Mis diagramas (aria-disabled, Pronto).
  - `{% if request.resolver_match.url_name == 'inicio' %}aria-current="page"{% endif %}` — Enlace activo subrayado.
  - `navbar__acciones (visitante)` — Iniciar sesión (boton--fantasma) y Crear cuenta (boton).
  - `navbar__acciones (con sesión)` — {% include 'components/menu_usuario.html' %}
  - `<button class="navbar__hamburguesa" :aria-expanded="abierto" aria-controls="menu-movil">` — Solo < 860 px.
  - `<div id="menu-movil" class="navbar__movil" x-show="abierto" x-cloak>` — Enlaces y botones apilados.

> Debe seguir conteniendo el <form method="post" action="/autenticacion/logout/"> (test_logout lo busca).

#### `inicio/templates/components/menu_usuario.html`

Capa: Componente · Acción: crear · Traza: LoginUI.cerrarSesion()

- **menu_usuario.html** _include_ — <div class="menu-usuario" x-data="menuUsuario()" @click.outside="abierto=false" @keydown.escape="abierto=false">
  - `botón con .avatar {{ user.nombre|iniciales }} y user.nombre` — aria-haspopup="menu" :aria-expanded.
  - `panel role="menu" x-show x-transition x-cloak` — Cabecera con nombre y correo; Mi perfil y Mis diagramas deshabilitados con «Pronto».
  - `<form method="post" action="{% url 'autenticacion:cerrar_sesion' %}">{% csrf_token %}` — Botón «Cerrar sesión» .menu-usuario__item--peligro.
  - `<noscript>` — Sin JS se muestra el form de cerrar sesión directamente.

#### `inicio/templates/components/logo.html · pie.html · ilustracion_uml.html`

Capa: Componente · Acción: crear · Traza: —

- **logo.html** _include_ — SVG de 36 px (caja de clase con 3 compartimentos y nodo naranja) + «Diagramador UML» y «Clases · Equipo · Código».
- **ilustracion_uml.html** _include_ — Lienzo con barra, presentes (AP, LR) y SVG Paciente–Consulta–Medico con la clase Consulta bloqueada por Luis. role="img" con aria-label. (doc: CU08 bloqueo)
- **pie.html** _include_ — «Diagramador UML · Ingeniería de Software I · UAGRM 2-2026».

> Copiar el SVG de la maqueta; colores solo con clases que usan tokens.

#### `inicio/templatetags/interfaz.py`

Capa: Presentación · Acción: crear · Traza: —

- **iniciales** _@register.filter_ — Iniciales para el avatar.
  - `iniciales(nombre: str) -> str` — Primeras letras de las dos primeras palabras en mayúscula: 'Ana Pérez' → 'AP'; vacío → '?'.

> Crear también templatetags/__init__.py.

#### `inicio/features/mostrar_inicio/views.py`

Capa: Presentación · Acción: editar · Traza: 10.5 Alcance

- **FUNCIONES** _tupla constante_ — 6 dicts {icono, titulo, texto, cus} con el texto exacto de la maqueta. (doc: CU05–CU14)
- **PASOS** _tupla constante_ — Dibuja, Colabora, Genera.
- **mostrar_inicio** _función vista_ — Igual que hoy, con contexto.
  - `mostrar_inicio(request) -> HttpResponse` — render(request, 'inicio/inicio.html', {'funciones': FUNCIONES, 'pasos': PASOS}).

#### `inicio/templates/inicio/inicio.html`

Capa: Plantilla · Acción: reescribir · Traza: Navegación CU01

- **inicio.html** _plantilla_ — extends base.html; head_extra carga inicio/css/inicio.css; block pie incluye pie.html.
  - `{% if user.is_authenticated %} → .bienvenida + .atajos + .vacio` — Variante con sesión.
  - `{% else %} → .heroe (texto + ilustracion_uml)` — Insignia UML 2.5, h1 con «en equipo» resaltado, 2 botones y 3 datos con ✓.
  - `section#funciones · {% for f in funciones %}` — 6 tarjetas .funcion con ícono, título, texto y CU.
  - `section#como-funciona · {% for p in pasos %}` — 3 pasos numerados con contador CSS + .llamado final.

#### `inicio/static/inicio/css/navegacion.css · inicio.css`

Capa: Estilos · Acción: crear · Traza: —

- **navegacion.css** _estilos_ — Bloque «navegacion.css» de la maqueta: .navbar sticky con blur, .marca, .navbar__enlace[aria-current], .menu-usuario, .avatar, .navbar__movil, cortes a 860 px.
- **inicio.css** _estilos_ — Bloque «inicio.css» de la maqueta: .heroe con rejilla de puntos, .lienzo, .uml, .funciones, .pasos, .llamado, .pie, .bienvenida, .atajos, .vacio.

#### `inicio/static/inicio/js/navegacion.js`

Capa: Comportamiento · Acción: crear · Traza: —

- **Alpine.data('menuNavegacion')** _componente Alpine_ — Menú móvil.
  - `abierto: false` — Estado.
  - `toggle()` — Abre o cierra.
  - `cerrar()` — Cierra (Escape, clic en enlace).
- **Alpine.data('menuUsuario')** _componente Alpine_ — Desplegable del avatar.
  - `abierto: false` — Se cierra con clic fuera o Escape.

### 6.3 Pantallas de acceso · A8 Pantallas de acceso

#### `inicio/templates/components/campo.html`

Capa: Componente · Acción: reescribir · Traza: RegistroUI · LoginUI

- **campo.html** _include_ — with campo, icono, validar_url (opcional).
  - `<div class="campo{% if campo.errors %} campo--error{% endif %}">` — Estado visual.
  - `<label class="campo__etiqueta" for="{{ campo.id_for_label }}">` — Etiqueta asociada.
  - `<div class="campo__control">{% include 'components/icono.html' with nombre=icono %}{{ campo }}</div>` — Ícono a la izquierda del input.
  - `<div class="campo__feedback" id="{{ campo.auto_id }}-feedback" aria-live="polite"{% if validar_url %} hx-post="{{ validar_url }}" hx-trigger="input changed delay:500ms from:#{{ campo.auto_id }}, blur from:#{{ campo.auto_id }}" hx-include="#{{ campo.auto_id }}, [name=nombre], [name=correo]" hx-swap="innerHTML"{% endif %}>` — Errores del servidor y respuesta HTMX en el mismo lugar.

> hx-include solo nombre y correo: la contraseña nunca va a validar/.

#### `inicio/templates/components/campo_password.html`

Capa: Componente · Acción: crear · Traza: —

- **campo_password.html** _include_ — with campo, fortaleza (bool).
  - `<div class="campo campo--con-boton" x-data="campoPassword()" @keyup="revisarMayus($event)" @keydown="revisarMayus($event)">` — Escucha en el contenedor.
  - `<button class="campo__ojo" type="button" @click="alternar($refs)" :aria-pressed="visible" :aria-label="…">` — Mostrar u ocultar.
  - `{% if fortaleza %} x-data="fortalezaPassword()" @input="evaluar($event.target.value)"` — .fortaleza[data-nivel] con 4 barras + .reglas con 4 ítems.
  - `<span class="campo__aviso" x-show="mayus" x-cloak>` — «Bloq Mayús está activado».

#### `inicio/templates/components/boton_enviar.html · errores_formulario.html`

Capa: Componente · Acción: crear y reescribir · Traza: CU02 3a/3b

- **boton_enviar.html** _include_ — <button class="boton boton--bloque boton--grande" :disabled="enviando" :aria-busy="enviando"> con .spinner x-show y x-text entre texto y texto_enviando.
- **errores_formulario.html** _include_ — Cada non_field_error como .alerta: --aviso si contiene «15 minutos» (variable bloqueado del contexto) y --error en otro caso; role="alert" e ícono.

> Para elegir el estilo sin comparar textos, A8 pide a A3 agregar 'bloqueado': True al contexto en el 429 (cambio de una línea en AutenticacionView._render).

#### `autenticacion/templates/autenticacion/login.html`

Capa: Plantilla · Acción: reescribir · Traza: LoginUI · 13.6

- **login.html** _plantilla_ — extends layouts/acceso.html.
  - `panel_titulo: «Tu equipo, <span>un mismo diagrama.</span>»` — Panel de marca.
  - `panel_puntos: 3 ítems con ícono check` — Tiempo real con bloqueo · Interoperable · Del modelo al código.
  - `panel_extra: mini diagrama Usuario–Diagrama` — Solo ≥ 900 px.
  - `tarjeta: h1, subtítulo, errores_formulario, campo (correo, icono='correo'), campo_password, next oculto, boton_enviar, pie con enlace a registro` — <form method="post" novalidate x-data="formularioEnvio()" @submit="enviando = true">

> Mantener name="next" (test_login lo busca).

#### `autenticacion/templates/autenticacion/registro.html`

Capa: Plantilla · Acción: reescribir · Traza: RegistroUI · 13.6

- **registro.html** _plantilla_ — extends layouts/acceso.html.
  - `panel_titulo: «Crea tu cuenta y <span>empieza a diagramar.</span>»` — Panel de marca.
  - `{% url 'autenticacion:validar_campo_registro' 'nombre' as url_nombre %} y lo mismo para correo` — URLs para HTMX.
  - `campo nombre (icono usuario, validar_url=url_nombre) · campo correo (icono correo, validar_url=url_correo)` — Validación en vivo.
  - `<div x-data="coincidenciaPassword()" @input="leer($event)"> envuelve password y confirmacion` — Coincidencia instantánea.
  - `campo_password password fortaleza=True · campo_password confirmacion` — Medidor y reglas.
  - `boton_enviar texto='Crear cuenta' texto_enviando='Creando cuenta…'` — Estado de carga.

> Mantener name="confirmacion" y los textos de error (test_registro).

#### `autenticacion/static/autenticacion/css/autenticacion.css`

Capa: Estilos · Acción: reescribir · Traza: —

- **autenticacion.css** _estilos_ — Bloque «autenticacion.css» de la maqueta: .acceso (2 columnas, 1 fila auto bajo 900 px), .acceso__panel oscuro con puntos, .acceso__mini, .tarjeta-acceso.

#### `autenticacion/static/autenticacion/js/acceso.js`

Capa: Comportamiento · Acción: crear · Traza: —

- **Alpine.data('campoPassword')** _componente Alpine_ — Ojo y Bloq Mayús.
  - `visible: false · mayus: false` — Estado.
  - `alternar()` — Busca el input del contenedor ($el.querySelector('input')), cambia type y devuelve el foco.
  - `revisarMayus(e)` — mayus = e.getModifierState('CapsLock').
- **Alpine.data('fortalezaPassword')** _componente Alpine_ — Medidor informativo. (doc: CU01 paso 4)
  - `nivel: 0 · reglas: []` — Estado.
  - `evaluar(valor: string)` — 4 reglas: ≥ 8 caracteres, no solo números, mezcla letras y no-letras, no contiene partes del nombre ni del usuario del correo (lee [name=nombre] y [name=correo] del form). nivel = reglas cumplidas, máximo 3 si < 12 caracteres.
  - `get texto()` — —, Débil, Regular, Buena, Fuerte.
- **Alpine.data('coincidenciaPassword')** _componente Alpine_ — Comparación instantánea. (doc: CU01 4a)
  - `password: '' · confirmacion: ''` — Estado.
  - `leer(e)` — Guarda e.target.value según e.target.name.
  - `get estado()` — '' si confirmacion vacía; 'ok' si coinciden; 'error' si no.

> Todo dentro de 'alpine:init'. Se carga desde layouts/acceso.html en block scripts.

### 6.4 Validación en vivo · A3 Validación en vivo

#### `autenticacion/features/registrar_usuario/views.py`

Capa: Presentación · Acción: agregar · Traza: RegistroCtr.validarCorreo()

- **ValidarCampoRegistroView** _clase(View)_ — Responde el parcial de feedback de un campo. (doc: existeCorreo(correo))
  - `CAMPOS = ('nombre', 'correo')` — Lista blanca.
  - `http_method_names = ['post'] · @method_decorator([csrf_protect, never_cache], name='dispatch')` — GET 405; sin token 403.
  - `post(self, request, campo: str) -> HttpResponse` — 404 si campo no está en CAMPOS. form = RegistroForm(request.POST); form.is_valid(); errores = form.errors.get(campo, []). Si campo == 'correo' y no hay errores: RegistrarUsuarioService().validar_correo() → CorreoYaRegistrado añade el mensaje de contrato. ok = 'Correo disponible' o '' según el caso.
  - `_parcial(self, request, errores, ok)` — render(request, 'autenticacion/parciales/feedback_campo.html', {...}).

> No registra nada ni lee contraseñas. Respuesta pequeña (< 1 KB).

#### `autenticacion/features/registrar_usuario/urls.py`

Capa: Presentación · Acción: agregar · Traza: —

- **path('registro/validar/<str:campo>/', ValidarCampoRegistroView.as_view(), name='validar_campo_registro')** _ruta_ — Nombre de contrato.

#### `autenticacion/templates/autenticacion/parciales/feedback_campo.html`

Capa: Plantilla · Acción: crear · Traza: —

- **feedback_campo.html** _parcial HTMX_ — {% for e in errores %}<span class="campo__error">ícono alerta + e</span>{% endfor %}{% if ok %}<span class="campo__ok">ícono check + ok</span>{% endif %}. Si el error es correo_existente, agrega el enlace a iniciar_sesion.

#### `autenticacion/features/registrar_usuario/forms.py · iniciar_sesion/forms.py · iniciar_sesion/views.py`

Capa: Presentación · Acción: editar · Traza: —

- **RegistroForm / LoginForm.__init__** _método_ — Atributos de accesibilidad y placeholders.
  - `__init__(self, *args, **kwargs)` — super(); para cada campo: widget.attrs['aria-describedby'] = f'{auto_id}-feedback' y placeholder de la maqueta ('Ana Pérez', 'tu@correo.com', 'Mínimo 8 caracteres', 'Repite la contraseña', 'Tu contraseña').
- **AutenticacionView._render** _método_ — Contexto extra. (doc: CU02 3b)
  - `_render(..., bloqueado: bool = False)` — Agrega 'bloqueado' al contexto; post() lo pasa en True en el 429.

> A3 es dueño de estos tres archivos en v2 para que A8 no toque Python.

## 7. Pruebas

### `inicio/tests/test_inicio.py` (A7 Inicio y navegación)

- [ ] GET / como visitante → 200, enlaces a registrar_usuario e iniciar_sesion, sin form de cerrar_sesion
- [ ] Se ven 6 tarjetas .funcion con su etiqueta de CU
- [ ] El enlace Inicio tiene aria-current="page" en /
- [ ] Con sesión → «Hola, Ana», avatar «AP» y form POST a /autenticacion/logout/ dentro del menú
- [ ] base.html incluye hx-headers con X-CSRFToken y el enlace «Saltar al contenido»
- [ ] alpine.min.js es el último <script> de la página
- [ ] iniciales('Ana Pérez') == 'AP'; iniciales('') == '?'

### `autenticacion/tests/test_validar_campo.py` (A3 Validación en vivo)

- [ ] POST correo existente → 200 y «Ese correo ya está registrado.»
- [ ] POST correo libre → «Correo disponible»
- [ ] POST correo con formato inválido → mensaje de formato de Django
- [ ] POST nombre de 1 letra → error de dominio del nombre
- [ ] POST campo 'password' → 404
- [ ] GET → 405
- [ ] POST sin CSRF con cliente_csrf → 403
- [ ] La respuesta nunca contiene el valor enviado en password
- [ ] No crea usuarios (count igual antes y después)

### `autenticacion/tests/test_interfaz_acceso.py` (A8 Pantallas de acceso)

- [ ] login.html carga autenticacion.css y acceso.js
- [ ] login contiene x-data="campoPassword()" y el botón con aria-label Mostrar contraseña
- [ ] Error de credenciales se pinta como .alerta--error con role="alert"
- [ ] Bloqueo (429) se pinta como .alerta--aviso
- [ ] registro contiene hx-post hacia validar/nombre/ y validar/correo/
- [ ] registro contiene .fortaleza y x-data="coincidenciaPassword()"
- [ ] Cada input tiene aria-describedby que apunta a un elemento existente

## 8. Tarjetas de tarea

### V0.1 · Bibliotecas y fuentes locales — A5 Sistema visual · Ola 0

- Depende de: nada
- Archivos (propios):
  - `inicio/static/vendor/`
- Pasos:
  1. Descargar htmx 2.0.4 y Alpine 3.14.9 de cdnjs y las dos fuentes de jsdelivr (URLs exactas en la ficha del archivo).
  2. Escribir vendor/LICENCIAS.md con versión, URL y licencia.
  3. Comprobar con collectstatic --dry-run que se encuentran.
- Listo cuando:
  - [ ] GET /static/vendor/htmx/htmx.min.js responde 200 con runserver
- Comandos:

```powershell
Invoke-WebRequest https://cdnjs.cloudflare.com/ajax/libs/htmx/2.0.4/htmx.min.js -OutFile src\diagramador\inicio\static\vendor\htmx\htmx.min.js
Invoke-WebRequest https://cdnjs.cloudflare.com/ajax/libs/alpinejs/3.14.9/cdn.min.js -OutFile src\diagramador\inicio\static\vendor\alpinejs\alpine.min.js
.\venv\Scripts\python.exe manage.py collectstatic --dry-run --noinput
```
- Documentar en:
  - `docs/arquitectura/decisiones/ADR-005-htmx-alpine-locales.md`

### V0.2 · Tokens, base.html, íconos y toasts — A5 Sistema visual · Ola 0

- Depende de: V0.1
- Archivos (propios):
  - `inicio/static/css/global.css`
  - `inicio/static/inicio/img/iconos.svg`
  - `inicio/templates/components/icono.html`
  - `inicio/templates/base.html`
  - `inicio/templates/components/mensajes.html`
  - `inicio/static/js/global.js`
- Pasos:
  1. Copiar los bloques 1–5 de CSS de docs/interfaz-v2/maqueta.html a global.css y añadir @font-face.
  2. Crear el sprite y el include icono.html.
  3. Reescribir base.html con el orden de scripts de contrato y hx-headers.
  4. Toasts en mensajes.html y componentes toast y formularioEnvio en global.js.
  5. Crear vacíos inicio/static/inicio/css/navegacion.css y inicio/static/inicio/js/navegacion.js para que base.html no dé 404 (A7 los llena).
- Listo cuando:
  - [ ] Las 36 pruebas siguen en verde
  - [ ] Todas las páginas usan Manrope y los tokens
  - [ ] En modo oscuro del sistema la página cambia de colores
- Comandos:

```powershell
.\venv\Scripts\python.exe -m pytest src/diagramador -q
.\venv\Scripts\python.exe manage.py runserver
```
- Documentar en:
  - `docs/autenticacion/interfaz.md (sección Sistema visual)`

### V0.3 · Layout de acceso — A5 Sistema visual · Ola 0

- Depende de: V0.2
- Archivos (propios):
  - `inicio/templates/layouts/acceso.html`
- Pasos:
  1. Crear el layout con sus bloques de contrato.
  2. Crear vacíos autenticacion/static/autenticacion/js/acceso.js si no existe (A8 lo llena).
- Listo cuando:
  - [ ] Una plantilla de prueba que extiende el layout renderiza panel y tarjeta

### V1.1 · Barra de navegación y menú de usuario — A7 Inicio y navegación · Ola 1

- Depende de: V0.2
- Archivos (propios):
  - `inicio/templates/components/navbar.html`
  - `inicio/templates/components/menu_usuario.html`
  - `inicio/templates/components/logo.html`
  - `inicio/templatetags/interfaz.py`
  - `inicio/static/inicio/css/navegacion.css`
  - `inicio/static/inicio/js/navegacion.js`
- Pasos:
  1. Copiar estructura y clases de la maqueta (comentario «components/navbar.html»).
  2. Filtro iniciales.
  3. Menú móvil con aria-expanded y Escape.
  4. Menú de usuario con el form POST de cerrar sesión y su <noscript>.
- Listo cuando:
  - [ ] Teclado: Tab llega a todos los enlaces, Escape cierra los menús
  - [ ] A 400 px se ve la hamburguesa y no hay scroll horizontal
  - [ ] test_logout sigue en verde
- Comandos:

```powershell
.\venv\Scripts\python.exe -m pytest src/diagramador/autenticacion/tests/test_logout.py -q
```
- Documentar en:
  - `docs/autenticacion/interfaz.md (Navegación)`

### V1.2 · Página de inicio (visitante y con sesión) — A7 Inicio y navegación · Ola 1

- Depende de: V1.1
- Archivos (propios):
  - `inicio/features/mostrar_inicio/views.py`
  - `inicio/templates/inicio/inicio.html`
  - `inicio/templates/components/ilustracion_uml.html`
  - `inicio/templates/components/pie.html`
  - `inicio/static/inicio/css/inicio.css`
- Pasos:
  1. FUNCIONES y PASOS en la vista.
  2. Héroe con ilustración UML, funciones, cómo funciona, llamado y pie.
  3. Variante con sesión: bienvenida, atajos con «Pronto» y estado vacío.
- Listo cuando:
  - [ ] Se ve igual que la maqueta en 1280 px y 400 px, claro y oscuro

### V1.3 · Pruebas de inicio — A7 Inicio y navegación · Ola 1

- Depende de: V1.2
- Archivos (propios):
  - `inicio/tests/test_inicio.py`
- Pasos:
  1. Escribir los 7 casos.
- Listo cuando:
  - [ ] test_inicio.py en verde
- Comandos:

```powershell
.\venv\Scripts\python.exe -m pytest src/diagramador/inicio -q
```

### V2.1 · Componentes de formulario — A8 Pantallas de acceso · Ola 1

- Depende de: V0.2
- Archivos (propios):
  - `inicio/templates/components/campo.html`
  - `inicio/templates/components/campo_password.html`
  - `inicio/templates/components/boton_enviar.html`
  - `inicio/templates/components/errores_formulario.html`
  - `autenticacion/static/autenticacion/js/acceso.js`
- Pasos:
  1. campo.html con ícono, feedback y atributos HTMX opcionales.
  2. campo_password con ojo, Bloq Mayús y fortaleza opcional.
  3. boton_enviar con spinner.
  4. errores_formulario como alerta (usa bloqueado del contexto).
  5. acceso.js con los tres componentes.
- Listo cuando:
  - [ ] Sin JS los formularios siguen funcionando
  - [ ] Lector de pantalla anuncia errores (aria-live)

### V2.2 · Pantallas de login y registro — A8 Pantallas de acceso · Ola 1

- Depende de: V2.1, V0.3
- Archivos (propios):
  - `autenticacion/templates/autenticacion/login.html`
  - `autenticacion/templates/autenticacion/registro.html`
  - `autenticacion/static/autenticacion/css/autenticacion.css`
  - `autenticacion/tests/test_interfaz_acceso.py`
- Pasos:
  1. Extender layouts/acceso.html con los textos de la maqueta.
  2. Conectar validar_url en nombre y correo (ruta de A3; si aún no existe, la prueba de hx-post queda marcada xfail hasta el merge).
  3. Escribir los 7 casos de test_interfaz_acceso.py.
- Listo cuando:
  - [ ] test_login, test_registro y test_interfaz_acceso en verde
  - [ ] Igual a la maqueta en los 4 estados (normal, error, bloqueo, registro con validación)
- Comandos:

```powershell
.\venv\Scripts\python.exe -m pytest src/diagramador/autenticacion -q
```
- Documentar en:
  - `docs/autenticacion/interfaz.md (Acceso)`

### V3.1 · Endpoint de validación en vivo — A3 Validación en vivo · Ola 1

- Depende de: V0.2
- Archivos (propios):
  - `autenticacion/features/registrar_usuario/views.py`
  - `autenticacion/features/registrar_usuario/urls.py`
  - `autenticacion/templates/autenticacion/parciales/feedback_campo.html`
  - `autenticacion/features/registrar_usuario/forms.py`
  - `autenticacion/features/iniciar_sesion/forms.py`
  - `autenticacion/features/iniciar_sesion/views.py`
  - `autenticacion/tests/test_validar_campo.py`
- Pasos:
  1. ValidarCampoRegistroView y su ruta.
  2. Parcial de feedback.
  3. aria-describedby y placeholders en los dos forms.
  4. bloqueado en el contexto del 429.
  5. 9 casos de prueba.
- Listo cuando:
  - [ ] test_validar_campo.py en verde
  - [ ] Las 36 pruebas anteriores siguen en verde
- Comandos:

```powershell
.\venv\Scripts\python.exe -m pytest src/diagramador/autenticacion -q
```
- Documentar en:
  - `docs/autenticacion/CU01-registrar-usuario.md (Validación en vivo)`

### V4.1 · Unir y verificar — A6 QA visual · Ola 2

- Depende de: V1.3, V2.2, V3.1
- Pasos:
  1. Merge en orden A5 → A3 → A7 → A8.
  2. check, ruff, lint-imports y pytest completos.
  3. Comparar cada pantalla con la maqueta a 1280 y 400 px, claro y oscuro.
  4. Recorrido solo con teclado y con JavaScript desactivado.
- Listo cuando:
  - [ ] Todas las pruebas en verde (36 + 23 nuevas)
  - [ ] Sin scroll horizontal a 400 px
  - [ ] Contraste AA en textos y botones
- Comandos:

```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\ruff.exe check .
.\venv\Scripts\lint-imports.exe
.\venv\Scripts\python.exe -m pytest src/diagramador -q
```
- Documentar en:
  - `docs/bitacora-agentes.md`

### V4.2 · Capturas y documentación — A6 QA visual · Ola 2

- Depende de: V4.1
- Archivos (propios):
  - `docs/autenticacion/capturas/`
  - `docs/autenticacion/interfaz.md`
  - `docs/autenticacion/cambios-documentacion-v3.md`
- Pasos:
  1. 8 capturas: inicio visitante, inicio con sesión + menú, login, login con error, login bloqueado, registro con validación, móvil inicio, móvil login.
  2. Actualizar interfaz.md y la lista de cambios para 13.6 y el Anexo B.
- Listo cuando:
  - [ ] Capturas listas para el manual de usuario (15.2)
- Documentar en:
  - `docs/autenticacion/interfaz.md`

## 9. Documentación en docs/

| Archivo | Responsable | Cuándo | Contenido |
|---|---|---|---|
| `docs/interfaz-v2/PLAN.md` | A5 | Ola 0 | Este plan, archivo por archivo. |
| `docs/interfaz-v2/maqueta.html` | — | Ya creada | Referencia visual exacta. Abrir en el navegador; cada bloque de CSS y HTML indica a qué archivo de Django se copia. |
| `docs/autenticacion/interfaz.md` | A5, A7, A8, A6 | Al cerrar cada tarea | Sistema visual, navegación, pantallas de acceso, accesibilidad y capturas. |
| `docs/arquitectura/decisiones/ADR-005-htmx-alpine-locales.md` | A5 | V0.1 | Por qué HTMX + Alpine servidos localmente y no una SPA ni un CDN. |
| `docs/autenticacion/CU01-registrar-usuario.md` | A3 | V3.1 | Sección Validación en vivo: endpoint, lista blanca y por qué nunca recibe la contraseña. |
| `docs/bitacora-agentes.md` | Todos | Al cerrar cada tarea | Entrada con el formato de siempre. |
| `docs/autenticacion/cambios-documentacion-v3.md` | A6 | V4.2 | Cambios para 13.6 (pantallas), 14.1 (HTMX y Alpine locales) y capturas del Anexo B. |

## 10. Cambios a llevar a documentacion.md (OneDrive)

- [ ] 13.6: reemplazar la tabla de pantallas de acceso e inicio por las nuevas (panel de marca + tarjeta; navbar con menú de usuario y menú móvil).
- [ ] 13.6: agregar la validación en vivo del registro (HTMX) y los componentes reutilizables.
- [ ] 14.1: precisar HTMX 2.0.4 y Alpine.js 3.14.9 servidos desde static/vendor, sin CDN.
- [ ] 15.2 y Anexo B: nuevas capturas de inicio, login y registro.
- [ ] 12.2: RegistroUI incluye ahora la consulta en vivo del correo (validarCorreo antes de enviar).

## 11. Fuera de alcance

- Continuar con Google y el botón correspondiente.
- Página de perfil (CU03): el menú la muestra como «Pronto».
- Mis diagramas y el lienzo (PAQ-02): solo enlaces deshabilitados.
- Selector de tema guardado en el usuario: el tema sigue al sistema.
