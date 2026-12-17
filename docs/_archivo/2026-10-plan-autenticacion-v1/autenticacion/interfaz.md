# Interfaz de autenticación

Responsable: A5 Interfaz (T5.1, T5.2).

## Pantallas

| Pantalla | Plantilla | Ruta (contrato) |
|---|---|---|
| Inicio | `inicio/inicio/inicio.html` | `/` (`inicio:inicio`) |
| Registro | `autenticacion/registro.html` | `/autenticacion/registro/` (`autenticacion:registrar_usuario`) |
| Inicio de sesión | `autenticacion/login.html` | `/autenticacion/login/` (`autenticacion:iniciar_sesion`) |
| Navbar sin sesión | `components/navbar.html` | enlaces a login y registro |
| Navbar con sesión | `components/navbar.html` | saludo con `user.nombre` + form POST a `autenticacion:cerrar_sesion` |

- `base.html` reescrito con bloques `title`, `head_extra` y `content`, y `<main id="contenido">`.
- El cierre de sesión **nunca** es un `<a href>`: es un `<form method="post">` con `{% csrf_token %}`.
- `login.html` incluye `errores_formulario.html` (flujos 3a/3b) y el campo oculto `next`.
- `registro.html` usa `novalidate` para que la validación la haga el servidor.
- Carga de CSS de acceso vía `{% block head_extra %}` → `autenticacion/css/autenticacion.css`.

## Componentes

| Componente | Uso |
|---|---|
| `components/campo.html` | `{% include ... with campo=form.<nombre> %}` — label, input, ayuda y errores con `id="{{ campo.auto_id }}-error"` |
| `components/errores_formulario.html` | `form.non_field_errors` en bloque `role="alert"` |
| `components/mensajes.html` | `class="mensaje mensaje--{{ message.tags }}"` para success/error/info |

## Accesibilidad

- Enlace y destino `Saltar al contenido` → `#contenido` (main con `id`).
- Cada input tiene `<label for>` asociado (verificado `id_nombre`, `id_correo`).
- Errores de campo con `role="alert"`; mensajes del sistema con `role="status"`.
- `:focus-visible` con contorno visible en `global.css`.
- Diseño de tarjeta a una columna por debajo de 30rem (probado a 400 px de ancho).

## Verificación (T5.1/T5.2)

- GET `/` → 200 con botones "Crear cuenta" e "Iniciar sesión" (cliente de prueba con nombres de contrato).
- Navbar anónima no contiene `cerrar_sesion`; plantillas registro/login renderizan con form de Django.

## Capturas

Pendientes: A6 las toma en T6.2 (prueba manual con el servidor real).
