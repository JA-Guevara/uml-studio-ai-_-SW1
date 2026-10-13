# CU02 · Iniciar y cerrar sesión

Responsable: A4 Sesión (T4.1–T4.3).

## Iniciar sesión — `/autenticacion/login/`

### Del análisis al código

| Capa | Análisis | Código |
|---|---|---|
| Frontera | LoginUI | `templates/autenticacion/login.html` + `LoginForm` (`features/iniciar_sesion/forms.py`) |
| Vista | AutenticacionView | `features/iniciar_sesion/views.py` |
| Control | AutenticacionCtr | `AutenticacionService` (`features/iniciar_sesion/services.py`) |
| Entidad | Usuario · Sesion | Usuario + `django_session` + `RegistroIntentos` (`infrastructure/intentos_acceso.py`) |

### Flujos cubiertos

- [x] Principal · GET muestra form; POST correcto crea sesión (clave rotada) y redirige a next seguro o LOGIN_REDIRECT_URL.
- [x] 3a · Credenciales incorrectas: mensaje genérico "Correo o contraseña incorrectos."; suma un intento.
- [x] 3b · Cinco fallos seguidos: 429 y "Demasiados intentos fallidos. Vuelve a intentarlo en 15 minutos." aunque la contraseña sea correcta.
- [x] Cuenta inactiva: mismo mensaje genérico que 3a (user_can_authenticate).
- [x] next externo (https://evil.example): se ignora y se usa LOGIN_REDIRECT_URL; next='/diagramas/' se respeta.
- [x] Correo con mayúsculas inicia sesión (get_by_natural_key normaliza).
- [x] Un login correcto reinicia el contador.
- [x] La clave de `RegistroIntentos` no contiene el correo en claro (sha256).
- [x] 2a/2b · Continuar con Google: fuera de alcance de este plan.

### Decisiones

- No se usa `AuthenticationForm`: el bloqueo y los mensajes viven en el servicio (contrato 4.3).
- `_url_siguiente` valida con `url_has_allowed_host_and_scheme`; el fallback usa `resolve_url(LOGIN_REDIRECT_URL)`.
- AccesoBloqueado responde 429; CredencialesInvalidas responde 200 con error general.
- `authenticate(request, correo=…, password=…)`: USERNAME_FIELD='correo'.

## Cerrar sesión — `/autenticacion/logout/`

### Del análisis al código

| Capa | Análisis | Código |
|---|---|---|
| Frontera | LoginUI.cerrarSesion() | Botón POST en `inicio/templates/components/navbar.html` |
| Vista | CerrarSesionView | `features/cerrar_sesion/views.py` |
| Control | AutenticacionCtr | `AutenticacionService.cerrar_sesion` |
| Entidad | Sesion | `django_session` (flush) |

### Flujos cubiertos

- [x] Principal · POST con CSRF → logout(), mensaje "Sesión cerrada." e 302 a login.
- [x] GET a /logout/: 405 y la sesión sigue (`http_method_names = ['post']`).
- [x] POST sin token CSRF: 403 (cliente con enforce_csrf_checks).
- [x] Visitante sin sesión hace POST: también redirige al login, sin error.
- [x] La navbar con sesión contiene un `<form method="post">` hacia cerrar_sesion.

### Decisiones

- Único cruce entre cortes: cerrar_sesion/views.py importa `AutenticacionService` desde `..iniciar_sesion.services` (13.2 no define services.py en cerrar_sesion).

### Evidencia

- `pytest tests/test_login.py tests/test_logout.py` → 15 passed (suite completa de módulo: 36 passed, 2026-10-12).
- Servidor real (runserver 127.0.0.1:8765, 2026-10-12): login con correo en mayúsculas y nombre en la navbar; logout por POST con "Sesión cerrada."; GET logout → 405; cinco fallos y sexto intento → 429 con el mensaje de bloqueo; credenciales incorrectas con mensaje genérico.
- Captura: pendiente para el usuario.
