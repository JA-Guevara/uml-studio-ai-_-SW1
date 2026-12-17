# Bitácora de agentes

Solo agregar entradas al final. Formato:

```
## AAAA-MM-DD · A# Nombre · T#.#
- Archivos:
- Qué se hizo:
- Pruebas: comando y resultado
- Decisiones o dudas:
- Siguiente paso:
```

## 2026-10-12 · Plan · creación
- Archivos: AGENTS.md, CLAUDE.md, docs/autenticacion/PLAN.md, plantillas de docs.
- Qué se hizo: plan de CU01 y CU02 dividido en 7 agentes y 4 olas.
- Siguiente paso: A0 ejecuta T0.1 (git) y T0.2 (alinear estructura con la 13.2).

## 2026-10-12 · A0 Arquitecto · T0.1
- Archivos: Proyecto/.git, .gitignore (ya existente, verificado).
- Qué se hizo: git init con rama main; commit inicial 'chore: esqueleto del monolito modular' (4815aa8); una rama por agente según ADR-004.
- Pruebas: git check-ignore .env → .env; git status no muestra .env, db.sqlite3 ni venv/.
- Decisiones o dudas: ninguna.
- Siguiente paso: T0.2 alinear autenticacion/ con la 13.2.

## 2026-10-12 · A0 Arquitecto · T0.2
- Archivos: autenticacion/ (ver ADR-001); docs/arquitectura/estructura.md; ADR-001.
- Qué se hizo: git mv de los casos de uso a features/*/services.py; errors.py → errores.py; infrastructure/persistence/models → infrastructure/models (+managers.py); identity/google.py → identidad_google.py; git rm de application/, infrastructure/persistence/ e infrastructure/identity/ (confirmado por el usuario); stubs de reglas_acceso, intentos_acceso, admin, plantillas, CSS y test_*.py.
- Pruebas: manage.py check → 0 issues; ruff check . → All checks passed (commit 6c61af1).
- Decisiones o dudas: cuenta_externa.py se conservó como marcador movido a infrastructure/models/; queda sin reexportar.
- Siguiente paso: T0.3 conftest.

## 2026-10-12 · A0 Arquitecto · T0.3
- Archivos: autenticacion/tests/conftest.py.
- Qué se hizo: fixtures password_valida, crear_usuario (usa get_user_model dentro de la fixture y pide db), cliente_csrf y autouse limpiar_cache.
- Pruebas: pytest --collect-only -q sobre autenticacion → sin errores (commit fbdd1d4).
- Decisiones o dudas: crear_usuario depende de la fixture db de pytest-django para que todo test que la use tenga base.
- Siguiente paso: T0.4 cerrar docs de la Ola 0.

## 2026-10-12 · A0 Arquitecto · T0.4
- Archivos: ADR-001, ADR-004, estructura.md (sección Autenticación), bitacora-agentes.md.
- Qué se hizo: revisión de AGENTS.md y PLAN.md (consistentes con T0.2); se documentan ramas y estructura 13.2.
- Pruebas: no aplica (documentación).
- Decisiones o dudas: ninguna.
- Siguiente paso: Ola 1 — A1 dominio, A2 persistencia e A5 interfaz en paralelo.

## 2026-10-12 · A1 Dominio · T1.1
- Archivos: domain/errores.py, domain/reglas_registro.py, domain/reglas_acceso.py, tests/test_reglas_registro.py, docs/autenticacion/README.md.
- Qué se hizo: cinco clases de error (ErrorAutenticacion, DatosRegistroInvalidos, CorreoYaRegistrado, CredencialesInvalidas, AccesoBloqueado); normalizar/validar nombre y correo; debe_bloquearse con MAX_INTENTOS_FALLIDOS=5 y MINUTOS_BLOQUEO=15; textos de contrato exactos en los mensajes.
- Pruebas: pytest test_reglas_registro.py → 10 passed; lint-imports → Contracts: 2 kept, 0 broken.
- Decisiones o dudas: validar_nombre lanza DatosRegistroInvalidos con mensaje de longitud; el nombre del error de confirmación usa el texto exacto del contrato.
- Siguiente paso: A2 consume normalizar_correo/normalizar_nombre en el manager (T2.1).

## 2026-10-12 · A2 Persistencia · T2.1–T2.3
- Archivos: infrastructure/models/{usuario,managers,__init__}.py, models.py, admin.py, migrations/0001_initial.py, config/settings/{base,dev,prod}.py, pyproject.toml, docs/autenticacion/modelo-usuario.md, ADR-002.
- Qué se hizo: Usuario(AbstractBaseUser, PermissionsMixin) con id UUID, columna activo y tabla autenticacion_usuario; UsuarioManager con create_user/create_superuser/get_by_natural_key/existe_correo usando las reglas del dominio; admin con UsuarioCreationForm/UsuarioChangeForm; AUTH_USER_MODEL, LOGIN_URL, LOGIN_REDIRECT_URL, LOGOUT_REDIRECT_URL, SESSION_COOKIE_AGE=8h y MinimumLengthValidator min_length=8; CACHES LocMem en dev y Redis en prod; redis>=5,<9 en dependencies.
- Pruebas: manage.py shell imprime autenticacion_usuario; manage.py check → 0 issues; migrate OK; create_superuser 'admin@uagrm.edu.bo' con id UUID; makemigrations --check → No changes detected; ruff check . → All checks passed.
- Decisiones o dudas: db.sqlite3 no existía, no hizo falta avisar ni borrar; el superusuario de prueba usa la contraseña del contrato de pruebas.
- Siguiente paso: A5 interfaz (T5.1/T5.2) en la Ola 1.

## 2026-10-12 · A5 Interfaz · T5.1–T5.2
- Archivos: inicio/templates/{base.html,components/{navbar,campo,errores_formulario,mensajes}.html,inicio/inicio.html}, inicio/static/css/global.css, autenticacion/templates/autenticacion/{registro,login}.html, autenticacion/static/autenticacion/css/autenticacion.css, docs/autenticacion/interfaz.md.
- Qué se hizo: base.html legible con head_extra y main#contenido; navbar con/sin sesión (logout por POST con CSRF); componentes campo y errores_formulario; mensajes con clase por tags; inicio con botones de acceso o saludo; variables CSS, .boton, .campo, .mensaje--*, :focus-visible; tarjeta-acceso de registro/login; plantillas con los contextos de contrato (form, next) y novalidate.
- Pruebas: cliente de prueba con ROOT_URLCONF temporal (nombres de contrato): GET / → 200, botones presentes, id=contenido, sin cerrar_sesion en anónima; render de registro.html con label id_nombre y login.html con id_correo + next oculto.
- Decisiones o dudas: como las rutas de contrato aún no existen (A3/A4 en Ola 2), la verificación de páginas completas se delega a test_registro/test_login y a A6; en la rama de A5 se usó un conf temporal solo para la comprobación.
- Siguiente paso: Ola 2 — A3 registro y A4 sesión; A5 queda mergeada como parte de la Ola 1.

## 2026-10-12 · A3 Registro · T3.1–T3.2
- Archivos: features/registrar_usuario/{services,forms,views,urls}.py, tests/test_registro.py, docs/autenticacion/CU01-registrar-usuario.md.
- Qué se hizo: DatosRegistro frozen con password repr=False; RegistrarUsuarioService con validar_correo, transaction.atomic e IntegrityError→CorreoYaRegistrado; RegistroForm con clean_nombre/clean_correo/clean (confirmación + validate_password)/a_datos; RegistroView con dispatch anti-duplicado, sensitive_post_parameters, csrf_protect y never_cache; ruta registro/registrar_usuario; 11 casos de prueba.
- Pruebas: en la rama A3, 6/11 pasan (las 5 HTTP dependen de la ruta iniciar_sesion de A4). Tras merge a main: 11/11.
- Decisiones o dudas: como login.html y registro.html se enlazan mutuamente, ninguna rama pasa sola al 100%; la verificación completa se hace tras unir A3 y A4 (apuntado en el merge de Ola 2).
- Siguiente paso: A4 Sesión.

## 2026-10-12 · A4 Sesión · T4.1–T4.3
- Archivos: infrastructure/intentos_acceso.py, features/iniciar_sesion/{forms,services,views,urls}.py, features/cerrar_sesion/{views,urls}.py, tests/test_login.py, tests/test_logout.py, ADR-003, docs/autenticacion/CU02-iniciar-cerrar-sesion.md.
- Qué se hizo: RegistroIntentos con clave sha256, expiración 15 min e inyección de caché; LoginForm; AutenticacionService (autenticar/crear_sesion/iniciar_sesion/cerrar_sesion) con bloqueo previo y limpieza al acertar; AutenticacionView con _url_siguiente seguro y 429 en bloqueo; CerrarSesionView solo POST con mensaje de contrato; 15 casos de prueba.
- Pruebas: en la rama A4, 8/15 (el resto depende de la ruta registro de A3). Tras merge a main: 36/36 del módulo completo (incluye login/logout).
- Decisiones o dudas: fallback de next con resolve_url(LOGIN_REDIRECT_URL); el único cruce permitido cerrar_sesion→iniciar_sesion.services se mantuvo.
- Siguiente paso: Ola 3 — A6 verifica todo unido en main.

## 2026-10-12 · A6 QA e integración · T6.1–T6.3
- Archivos: pyproject.toml ([tool.importlinter] contrato nuevo), docs/autenticacion/cambios-documentacion-v3.md, docs/autenticacion/README.md, docs/autenticacion/{CU01,CU02}.md, docs/arquitectura/decisiones/ADR-003.
- Qué se hizo: unión de A1, A2, A5, A3 y A4 en main (A3 y A4 juntos porque sus plantillas se enlazan); ajuste de pruebas tras el merge (fixture cliente_csrf, aserciones sin assertTemplateUsed); contrato forbidden 'Autenticacion sin otros modulos del negocio'; recorrido de punta a punta con los 6 mensajes de contrato; cierre de documentación de CU01/CU02/interfaz/modelo y cambios para documentacion.md.
- Pruebas: manage.py check → 0 issues; ruff check . → All checks passed; lint-imports → 3 contracts kept, 0 broken; makemigrations --check → No changes detected; pytest autenticacion → 36 passed; punta a punta → registro_ok, correo_existente, no_coinciden, login_navbar, logout, bloqueo y credenciales OK.
- Decisiones o dudas: A6 fusionó A3 y A4 en la misma sesión porque ninguna rama pasaba sola (enlaces cruzados registro↔login); se documenta como desviación del orden A3→A4 sin cambiar contratos. Capturas de navegador y migración a Supabase quedan pendientes del usuario.
- Siguiente paso: PAQ-01 CU01/CU02 completados. Capturas manuales (T6.2) y aplicación de los cambios a documentacion.md de OneDrive por parte del usuario.

## 2026-10-12 · A6 QA e integración · T6.2 (servidor real)
- Archivos: ninguno nuevo; PLAN.md §§7–8 con los 66 checkboxes marcados.
- Qué se hizo: runserver en 127.0.0.1:8765 y recorrido manual por HTTP con curl (cookies + CSRF): GET / con botones; GET/POST registro con los mensajes registro_ok, correo_existente y no_coinciden (cookie messages + render en login); login con correo en mayúsculas mostrando el nombre en la navbar; logout 302 con cookie messages ("Sesión cerrada."); GET logout → 405; cinco fallos y sexto intento → 429 con el mensaje de bloqueo; credenciales incorrectas con mensaje genérico.
- Pruebas: 6 mensajes de contrato verificados tal cual sobre el servidor real; servidor detenido al terminar.
- Decisiones o dudas: las capturas de pantalla del navegador siguen pendientes para el usuario (no hay navegador en este entorno); el marcado del PLAN.md refleja el estado real de las 36 pruebas y las 17 tareas.
- Siguiente paso: revisión del usuario; aplicar cambios a documentacion.md y decidir migración a Supabase.

## 2026-10-13 · Revisión · Interfaz v2
- Archivos: docs/interfaz-v2/PLAN.md, docs/interfaz-v2/maqueta.html, AGENTS.md (sección Interfaz v2).
- Qué se hizo: revisión de main. La lógica de CU01/CU02 está completa (36 pruebas en verde, verificadas de nuevo). La interfaz quedó mínima porque el plan v1 pedía «lo justo»: sin marca, sin navegación completa, sin HTMX ni Alpine. Se creó la maqueta de referencia y el plan v2 (5 agentes, 3 olas, 11 tareas, 23 pruebas nuevas).
- Siguiente paso: A5 ejecuta V0.1–V0.3 (sistema visual) en la rama feat/v2-a5-sistema.
