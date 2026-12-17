# Plan Autenticación PAQ-01 — plan de trabajo multiagente

Versión 1.0 · 2026-10-12 · Alcance: CU01 Registrar usuario · CU02 Iniciar y cerrar sesión (correo y contraseña)

Stack: Python 3.12 · Django 6.1.2 (venv actual) · SQLite en dev · PostgreSQL/Supabase en prod · pytest-django · ruff · import-linter

Rutas de código relativas a `Proyecto/src/diagramador/`. Fuente: documentacion.md v3: 11.5 (CU01, CU02), 12.2–12.4 (análisis), 13.2 (estructura), 13.4.2 (tablas), 13.6 (pantallas) y diagramas CU01/CU02.

> Regla de oro: cada archivo tiene **un solo dueño**. Si necesitas cambiar un archivo que no es tuyo, anótalo en `docs/bitacora-agentes.md` y avisa al dueño.

## 1. Diagnóstico del proyecto

| Estado | Hallazgo | Detalle |
|---|---|---|
| OK | Esqueleto modular listo | src/diagramador/ con 9 apps registradas, settings base/dev/prod, ASGI con Channels, deploy/ y pruebas reales de conexión a PostgreSQL y Redis. |
| OK | Producción endurecida | prod.py exige SECRET_KEY, ALLOWED_HOSTS, TLS en PostgreSQL y REDIS_URL; cookies seguras y HSTS. |
| BLOQUEANTE | No existe el modelo Usuario | Todos los archivos de autenticacion son marcadores de una línea y AUTH_USER_MODEL no está definido. Debe resolverse antes del primer migrate, o habrá que rehacer migraciones. |
| BLOQUEANTE | Sin repositorio git | Proyecto/ no tiene .git. Con varios agentes en paralelo no hay ramas, historial ni forma segura de unir cambios. |
| REVISAR | Estructura distinta a la 13.2 | El código usa application/use_cases, application/ports, persistence/repositories, identity/ y errors.py. La documentación pide features/<caso>/services.py, infrastructure/models/ y errores.py. |
| REVISAR | Inicio sin acceso | navbar.html solo enlaza a Inicio; no hay botones de registro, login ni cerrar sesión, y los mensajes no tienen estilos. |
| NOTA | Versión de Django | La doc propone 5.2 LTS y el venv tiene 6.1.2. El plan usa APIs válidas en ambas (logout solo por POST, AdminUserCreationForm). |

## 2. Agentes

| Agente | Rol | Rama |
|---|---|---|
| **A0 Arquitecto** | Reestructura carpetas, git, conftest y esqueleto de docs. Abre el trabajo. | `chore/a0-estructura` |
| **A1 Dominio** | Reglas y errores en Python puro, sin Django. | `feat/a1-dominio` |
| **A2 Persistencia** | Modelo Usuario, manager, admin, settings y migración 0001. | `feat/a2-usuario` |
| **A3 Registro** | Corte vertical CU01: form, servicio, vista, ruta y pruebas. | `feat/a3-registro` |
| **A4 Sesión** | Cortes CU02: login con bloqueo por intentos y logout. | `feat/a4-sesion` |
| **A5 Interfaz** | Carcasa de inicio, componentes de formulario y plantillas de autenticación. | `feat/a5-interfaz` |
| **A6 QA e integración** | Une ramas, contratos de import-linter, prueba de punta a punta y cierre de docs. | `main` |

## 3. Olas de trabajo

### Ola 0 · Cimientos

- Agentes: A0 Arquitecto
- Tareas: T0.1, T0.2, T0.3, T0.4
- Resultado: Estructura igual a la 13.2, repositorio git, conftest y docs vacías listas para llenar.

### Ola 1 · Núcleo en paralelo

- Agentes: A1 Dominio, A2 Persistencia, A5 Interfaz
- Tareas: T1.1, T2.1, T2.2, T2.3, T5.1, T5.2
- Resultado: Reglas de dominio, modelo Usuario con su migración, settings de acceso y plantillas.

### Ola 2 · Cortes verticales

- Agentes: A3 Registro, A4 Sesión
- Tareas: T3.1, T3.2, T4.1, T4.2, T4.3
- Resultado: Registro, inicio y cierre de sesión funcionando con sus pruebas.

### Ola 3 · Integración

- Agentes: A6 QA e integración
- Tareas: T6.1, T6.2, T6.3
- Resultado: Todo unido en main, verificaciones verdes, prueba manual y documentación cerrada.

```mermaid
flowchart LR
  T0_1["T0.1 Iniciar git y rama base\nA0"]
  T0_2["T0.2 Alinear autenticacion con la 13.2\nA0"]
  T0_3["T0.3 conftest y fixtures compartidas\nA0"]
  T0_4["T0.4 Reglas para agentes y docs vacías\nA0"]
  T1_1["T1.1 Reglas y errores del dominio\nA1"]
  T2_1["T2.1 Modelo Usuario y manager\nA2"]
  T2_2["T2.2 Settings de acceso y caché\nA2"]
  T2_3["T2.3 Migración 0001 y admin\nA2"]
  T5_1["T5.1 Carcasa de inicio y componentes\nA5"]
  T5_2["T5.2 Plantillas de registro y login\nA5"]
  T3_1["T3.1 Servicio y formulario de registro\nA3"]
  T3_2["T3.2 Vista y ruta de registro\nA3"]
  T4_1["T4.1 Contador de intentos\nA4"]
  T4_2["T4.2 Iniciar sesión\nA4"]
  T4_3["T4.3 Cerrar sesión\nA4"]
  T6_1["T6.1 Unir ramas y contratos de import-linter\nA6"]
  T6_2["T6.2 Prueba manual de punta a punta\nA6"]
  T6_3["T6.3 Cierre de documentación\nA6"]
  T0_1 --> T0_2
  T0_2 --> T0_3
  T0_1 --> T0_4
  T0_2 --> T1_1
  T0_2 --> T2_1
  T2_1 --> T2_2
  T2_2 --> T2_3
  T1_1 --> T2_3
  T0_2 --> T5_1
  T5_1 --> T5_2
  T1_1 --> T3_1
  T2_3 --> T3_1
  T3_1 --> T3_2
  T5_2 --> T3_2
  T1_1 --> T4_1
  T2_2 --> T4_1
  T4_1 --> T4_2
  T2_3 --> T4_2
  T5_2 --> T4_2
  T4_2 --> T4_3
  T5_1 --> T4_3
  T3_2 --> T6_1
  T4_3 --> T6_1
  T5_2 --> T6_1
  T6_1 --> T6_2
  T6_2 --> T6_3
```

## 4. Contratos (no cambiar sin acuerdo)

Permiten que los agentes trabajen en paralelo sin esperar el código de otros.

### 4.1 Rutas

| Nombre | Ruta | Métodos | Vista |
|---|---|---|---|
| `autenticacion:registrar_usuario` | `/autenticacion/registro/` | GET, POST | `RegistroView` |
| `autenticacion:iniciar_sesion` | `/autenticacion/login/` | GET, POST | `AutenticacionView` |
| `autenticacion:cerrar_sesion` | `/autenticacion/logout/` | POST | `CerrarSesionView` |
| `inicio:inicio` | `/` | GET | `mostrar_inicio` |

### 4.2 Plantillas y contexto

| Plantilla | Contexto |
|---|---|
| `autenticacion/registro.html` | `form: RegistroForm (campos nombre, correo, password, confirmacion)` |
| `autenticacion/login.html` | `form: LoginForm (campos correo, password) · next: str` |
| `components/campo.html` | `{% include 'components/campo.html' with campo=form.correo %}` |
| `components/errores_formulario.html` | `{% include 'components/errores_formulario.html' with form=form %}` |

### 4.3 Mensajes (texto exacto)

| Clave | Tipo | Texto |
|---|---|---|
| registro_ok | success | Cuenta creada. Ya puedes iniciar sesión. |
| correo_existente | error de campo | Ese correo ya está registrado. ¿Quieres iniciar sesión? |
| no_coinciden | error de campo | Las contraseñas no coinciden. |
| credenciales | error general | Correo o contraseña incorrectos. |
| bloqueo | error general | Demasiados intentos fallidos. Vuelve a intentarlo en 15 minutos. |
| logout | info | Sesión cerrada. |

### 4.4 Firmas públicas

- `domain.reglas_registro.normalizar_correo(correo: str) -> str`
- `domain.reglas_registro.normalizar_nombre(nombre: str) -> str`
- `domain.reglas_registro.validar_nombre(nombre: str) -> str`
- `domain.reglas_registro.validar_confirmacion(password: str, confirmacion: str) -> None`
- `domain.reglas_acceso.debe_bloquearse(intentos_fallidos: int) -> bool`
- `Usuario.objects.create_user(correo, nombre, password=None, **campos) -> Usuario`
- `Usuario.objects.existe_correo(correo: str) -> bool`
- `RegistrarUsuarioService.registrar(datos: DatosRegistro) -> Usuario`
- `AutenticacionService.iniciar_sesion(request, correo, password) -> Usuario`
- `AutenticacionService.cerrar_sesion(request) -> None`
- `RegistroIntentos.registrar_fallo(correo) -> int · esta_bloqueado(correo) -> bool · limpiar(correo) -> None`

## 5. Vista por vista

### CU01 · Registrar usuario — `/autenticacion/registro/` (A3 Registro)

| Capa | Clase del análisis | Código | Archivo |
|---|---|---|---|
| Frontera | RegistroUI | registro.html + RegistroForm | `templates/autenticacion/registro.html` |
| Vista | RegistroView | RegistroView.get / post | `features/registrar_usuario/views.py` |
| Control | RegistroCtr | RegistrarUsuarioService | `features/registrar_usuario/services.py` |
| Entidad | Usuario | Usuario + UsuarioManager | `infrastructure/models/usuario.py` |

**Flujo principal**

1. **Visitante** → `GET /autenticacion/registro/` — RegistroView.get() muestra RegistroForm vacío (iniciar())
2. **Visitante** → `POST nombre, correo, password, confirmacion` — RegistroView.post() (continuar())
3. **RegistroForm** → `is_valid()` — clean_nombre, clean_correo, clean: coincidencia y fortaleza (validarFormulario())
4. **RegistroView** → `registrar(form.a_datos())` — RegistrarUsuarioService.registrar(datos) (registrar(datos))
5. **RegistrarUsuarioService** → `validar_correo(correo)` — Usuario.objects.existe_correo() (existeCorreo / correoDisponible)
6. **RegistrarUsuarioService** → `create_user(...)` — set_password() aplica PBKDF2 (cifrarPassword) y guarda (crear(usuario))
7. **RegistroView** → `messages.success + redirect` — 302 a autenticacion:iniciar_sesion (redirigir(login))

**Flujos alternativos**

- 4a · Faltan datos o no coinciden: 200 con errores en los campos, no se crea nada.
- 4 · Contraseña débil (validadores de Django): error en password.
- 5a · Correo existente: error en correo con enlace a iniciar sesión.
- Usuario ya autenticado entra a /registro/: redirige a LOGIN_REDIRECT_URL.

### CU02 · Iniciar sesión — `/autenticacion/login/` (A4 Sesión)

| Capa | Clase del análisis | Código | Archivo |
|---|---|---|---|
| Frontera | LoginUI | login.html + LoginForm | `templates/autenticacion/login.html` |
| Vista | AutenticacionView | AutenticacionView.get / post | `features/iniciar_sesion/views.py` |
| Control | AutenticacionCtr | AutenticacionService | `features/iniciar_sesion/services.py` |
| Entidad | Usuario · Sesion | Usuario + django_session + RegistroIntentos | `infrastructure/intentos_acceso.py` |

**Flujo principal**

1. **Visitante** → `GET /autenticacion/login/?next=…` — AutenticacionView.get() muestra LoginForm (iniciar())
2. **Visitante** → `POST correo, password` — AutenticacionView.post() (ingresar credenciales)
3. **AutenticacionView** → `iniciar_sesion(request, correo, password)` — AutenticacionService (autenticar(correo, password))
4. **AutenticacionService** → `esta_bloqueado(correo)` — RegistroIntentos consulta la caché (flujo 3b)
5. **AutenticacionService** → `authenticate(request, correo=…, password=…)` — ModelBackend: buscarPorCorreo + verificarPassword
6. **AutenticacionService** → `crear_sesion(request, usuario)` — login(): nueva clave de sesión en django_session (crear(usuario))
7. **AutenticacionView** → `redirect(next seguro o LOGIN_REDIRECT_URL)` — 302 (redirigir(mis diagramas))

**Flujos alternativos**

- 3a · Credenciales incorrectas: mensaje genérico, sin decir qué dato falló; suma un intento.
- 3b · Cinco fallos seguidos con el mismo correo: 429 y aviso de 15 minutos, aunque la contraseña sea correcta.
- Cuenta inactiva: mismo mensaje genérico que 3a.
- next externo (https://otro-sitio): se ignora y se usa LOGIN_REDIRECT_URL.
- 2a/2b · Continuar con Google: fuera de alcance de este plan.

### CU02 · Cerrar sesión — `/autenticacion/logout/` (A4 Sesión)

| Capa | Clase del análisis | Código | Archivo |
|---|---|---|---|
| Frontera | LoginUI.cerrarSesion() | Botón POST en navbar.html | `inicio/templates/components/navbar.html` |
| Vista | AutenticacionView | CerrarSesionView.post | `features/cerrar_sesion/views.py` |
| Control | AutenticacionCtr | AutenticacionService.cerrar_sesion | `features/iniciar_sesion/services.py` |
| Entidad | Sesion | django_session | `django.contrib.sessions` |

**Flujo principal**

1. **Diagramador** → `POST /autenticacion/logout/ con CSRF` — CerrarSesionView.post() (cerrarSesion())
2. **CerrarSesionView** → `cerrar_sesion(request)` — AutenticacionService.cerrar_sesion (cerrarSesion())
3. **AutenticacionService** → `logout(request)` — flush(): borra la fila de django_session (delete(clave))
4. **CerrarSesionView** → `messages.info + redirect` — 302 a autenticacion:iniciar_sesion (redirigir(login))

**Flujos alternativos**

- GET a /logout/: 405, nunca cierra sesión (evita cierres por enlaces o imágenes).
- POST sin token CSRF: 403.
- Visitante sin sesión hace POST: también redirige al login, sin error.

## 6. Archivo por archivo

### 6.1 Dominio · A1 Dominio

#### `autenticacion/domain/errores.py`

Capa: Dominio · Acción: mover y escribir · Traza: Flujos alternativos de CU01 y CU02

- **ErrorAutenticacion** _clase(Exception)_ — Base de los errores del módulo; guarda un mensaje legible para el usuario.
  - `__init__(self, mensaje: str | None = None) -> None` — Usa self.mensaje_por_defecto si no recibe mensaje y llama a super().__init__(mensaje).
  - `mensaje_por_defecto: str = 'No se pudo completar la operación.'` — Atributo de clase que cada subclase redefine.
- **DatosRegistroInvalidos** _clase(ErrorAutenticacion)_ — Dato de registro fuera de regla. (doc: CU01 4a)
  - `__init__(self, campo: str, mensaje: str) -> None` — Guarda self.campo para que el formulario marque el campo correcto.
- **CorreoYaRegistrado** _clase(ErrorAutenticacion)_ — mensaje_por_defecto = texto de contrato 'correo_existente'. (doc: CU01 5a)
- **CredencialesInvalidas** _clase(ErrorAutenticacion)_ — mensaje_por_defecto = texto de contrato 'credenciales'. (doc: CU02 3a)
- **AccesoBloqueado** _clase(ErrorAutenticacion)_ — Demasiados intentos fallidos. (doc: CU02 3b)
  - `__init__(self, minutos: int) -> None` — Guarda self.minutos y arma el texto de contrato 'bloqueo'.

> Renombrar domain/errors.py a errores.py (13.2).

> Sin imports de Django.

#### `autenticacion/domain/reglas_registro.py`

Capa: Dominio · Acción: escribir · Traza: CU01 pasos 4–5 · RegistroCtr.validarCorreo()

- **LONGITUD_MIN_NOMBRE = 2 · LONGITUD_MAX_NOMBRE = 120 · LONGITUD_MAX_CORREO = 254** _constantes_ — Coinciden con VARCHAR(120) y VARCHAR(254). (doc: 13.4.2 autenticacion_usuario)
- **normalizar_correo** _función_ — Forma canónica del correo para guardar y comparar. (doc: existeCorreo(correo))
  - `normalizar_correo(correo: str) -> str` — Devuelve correo.strip().lower(). Si recibe None o vacío devuelve ''.
- **normalizar_nombre** _función_ — Limpia espacios.
  - `normalizar_nombre(nombre: str) -> str` — ' '.join(nombre.split()): quita bordes y espacios repetidos.
- **validar_nombre** _función_ — Regla de longitud del nombre. (doc: validarFormulario())
  - `validar_nombre(nombre: str) -> str` — Normaliza; si la longitud está fuera de [2, 120] lanza DatosRegistroInvalidos('nombre', …). Devuelve el nombre normalizado.
- **validar_confirmacion** _función_ — Compara contraseña y confirmación. (doc: CU01 4a)
  - `validar_confirmacion(password: str, confirmacion: str) -> None` — Si son distintas lanza DatosRegistroInvalidos('confirmacion', 'Las contraseñas no coinciden.').

> La fortaleza de la contraseña la validan los AUTH_PASSWORD_VALIDATORS de Django en el formulario, no aquí.

#### `autenticacion/domain/reglas_acceso.py`

Capa: Dominio · Acción: crear · Traza: CU02 3b

- **MAX_INTENTOS_FALLIDOS = 5 · MINUTOS_BLOQUEO = 15** _constantes_ — Política de bloqueo temporal. (doc: CU02 3b)
- **debe_bloquearse** _función_ — Decide el bloqueo sin saber dónde se cuentan los intentos. (doc: CU02 3b)
  - `debe_bloquearse(intentos_fallidos: int) -> bool` — True cuando intentos_fallidos >= MAX_INTENTOS_FALLIDOS.

> Archivo nuevo: se agrega a la 13.2 en el cierre de docs.

### 6.2 Persistencia y configuración · A2 Persistencia

#### `autenticacion/infrastructure/models/managers.py`

Capa: Infraestructura · Acción: mover y escribir · Traza: Usuario.existeCorreo · crear(usuario) · cifrarPassword()

- **UsuarioManager** _clase(BaseUserManager)_ — Crea usuarios por correo y consulta disponibilidad. (doc: Usuario)
  - `use_in_migrations = True` — Permite usar el manager dentro de migraciones.
  - `_crear_usuario(self, correo: str, nombre: str, password: str | None, **campos) -> Usuario` — ValueError si falta correo; normalizar_correo y normalizar_nombre; self.model(...); set_password(password) (PBKDF2); save(using=self._db).
  - `create_user(self, correo: str, nombre: str, password: str | None = None, **campos) -> Usuario` — setdefault is_staff=False, is_superuser=False y llama a _crear_usuario.
  - `create_superuser(self, correo: str, nombre: str, password: str | None = None, **campos) -> Usuario` — setdefault is_staff=True, is_superuser=True; ValueError si alguno llega en False.
  - `get_by_natural_key(self, correo: str) -> Usuario` — self.get(correo=normalizar_correo(correo)); así el login acepta mayúsculas.
  - `existe_correo(self, correo: str) -> bool` — self.filter(correo=normalizar_correo(correo)).exists().

> Mover desde infrastructure/persistence/managers.py.

> Importa solo domain.reglas_registro.

#### `autenticacion/infrastructure/models/usuario.py`

Capa: Infraestructura · Acción: mover y escribir · Traza: Entidad Usuario · tabla autenticacion_usuario (13.4.2)

- **Usuario** _clase(AbstractBaseUser, PermissionsMixin)_ — Usuario propio del sistema; se identifica por correo. (doc: «entity» Usuario)
  - `id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)` — id UUID (13.4.2).
  - `nombre = CharField('nombre', max_length=120)` — nombre VARCHAR(120).
  - `correo = EmailField('correo', max_length=254, unique=True)` — UNIQUE correo.
  - `is_active = BooleanField('activo', default=True, db_column='activo')` — Django lee is_active; la columna se llama activo como en la doc.
  - `is_staff = BooleanField('acceso al admin', default=False)` — Necesario para createsuperuser y /admin/.
  - `fecha_registro = DateTimeField(default=timezone.now, editable=False)` — fecha_registro TIMESTAMPTZ.
  - `objects = UsuarioManager()` — Manager propio.
  - `USERNAME_FIELD = 'correo' · EMAIL_FIELD = 'correo' · REQUIRED_FIELDS = ['nombre']` — Login por correo; createsuperuser pide nombre.
  - `class Meta: db_table = 'autenticacion_usuario'; ordering = ['-fecha_registro']; verbose_name = 'usuario'` — Nombre de tabla explícito.
  - `clean(self) -> None` — super().clean(); self.correo = normalizar_correo(self.correo); self.nombre = normalizar_nombre(self.nombre).
  - `__str__(self) -> str` — Devuelve self.correo.
  - `get_full_name(self) -> str · get_short_name(self) -> str` — Devuelven nombre completo y primer nombre (los usa el admin).

> password y last_login vienen de AbstractBaseUser; is_superuser, groups y user_permissions de PermissionsMixin.

> Mover desde infrastructure/persistence/models/usuario.py.

#### `autenticacion/infrastructure/models/__init__.py`

Capa: Infraestructura · Acción: escribir · Traza: —

- **from .usuario import Usuario** _reexporta_ — __all__ = ['Usuario'].

#### `autenticacion/models.py`

Capa: Infraestructura · Acción: editar · Traza: 13.2: re-exporta los modelos

- **from .infrastructure.models import Usuario  # noqa: F401** _reexporta_ — Django descubre el modelo desde aquí; __all__ = ['Usuario'].

> Sin esto, makemigrations no ve el modelo.

#### `autenticacion/admin.py`

Capa: Presentación (admin) · Acción: crear · Traza: 14.4 paso 8 (createsuperuser)

- **UsuarioCreationForm** _clase(AdminUserCreationForm)_ — Alta desde el admin.
  - `class Meta: model = Usuario; fields = ('correo', 'nombre')` — Reemplaza username por correo y nombre.
- **UsuarioChangeForm** _clase(UserChangeForm)_ — Edición desde el admin.
  - `class Meta: model = Usuario; fields = ('correo', 'nombre', 'is_active', 'is_staff')` — Campos editables.
- **UsuarioAdmin** _clase(UserAdmin), @admin.register(Usuario)_ — Listado y edición de usuarios.
  - `form = UsuarioChangeForm · add_form = UsuarioCreationForm` — Formularios propios.
  - `list_display = ('correo', 'nombre', 'is_active', 'is_staff', 'fecha_registro')` — Columnas del listado.
  - `search_fields = ('correo', 'nombre') · ordering = ('correo',) · list_filter = ('is_active', 'is_staff')` — Búsqueda y filtros.
  - `readonly_fields = ('fecha_registro', 'last_login')` — Fechas solo lectura.
  - `fieldsets / add_fieldsets` — Secciones: Cuenta (correo, password), Datos (nombre), Permisos (is_active, is_staff, is_superuser, groups), Fechas. Alta: correo, nombre, usable_password, password1, password2.

#### `config/settings/base.py`

Capa: Configuración · Acción: editar · Traza: RNF01

- **AUTH_USER_MODEL = 'autenticacion.Usuario'** _ajuste_ — Antes del primer migrate. Borra el comentario pendiente de la línea final.
- **LOGIN_URL = 'autenticacion:iniciar_sesion'** _ajuste_ — Destino de @login_required.
- **LOGIN_REDIRECT_URL = 'inicio:inicio'** _ajuste_ — Temporal: cambiar a 'diagramas:lista' cuando exista Mis diagramas. (doc: CU02 paso 5)
- **LOGOUT_REDIRECT_URL = 'autenticacion:iniciar_sesion'** _ajuste_ — Destino tras cerrar sesión. (doc: redirigir(login))
- **SESSION_COOKIE_AGE = 60 * 60 * 8** _ajuste_ — Sesión de 8 horas; HttpOnly y SameSite=Lax quedan por defecto. (doc: RNF01)
- **MinimumLengthValidator OPTIONS {'min_length': 8}** _ajuste_ — Explícito para que la doc y el código digan lo mismo. (doc: CU01 paso 4)

> Dueño único de settings: A2. A4 no los toca.

#### `config/settings/dev.py · prod.py`

Capa: Configuración · Acción: editar · Traza: CU02 3b

- **dev: CACHES = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}}** _ajuste_ — Contador de intentos en memoria.
- **prod: CACHES = {'default': {'BACKEND': 'django.core.cache.backends.redis.RedisCache', 'LOCATION': os.environ['REDIS_URL']}}** _ajuste_ — Contador compartido entre procesos de Daphne.

> Añadir 'redis>=5,<9' a dependencies de pyproject.toml (ya está instalado en el venv).

#### `autenticacion/migrations/0001_initial.py`

Capa: Infraestructura · Acción: generar · Traza: 13.4.2

- **makemigrations autenticacion** _generado_ — Debe crear autenticacion_usuario con id UUID. Revisarla a mano antes de commit; no editarla después.

> Solo contra SQLite (settings.dev). Supabase lo migra A6 con confirmación del usuario.

### 6.3 Registro CU01 · A3 Registro

#### `autenticacion/features/registrar_usuario/forms.py`

Capa: Presentación · Acción: escribir · Traza: «boundary» RegistroUI

- **RegistroForm** _clase(forms.Form)_ — Valida la entrada del registro. (doc: RegistroUI: nombre, correo, password, confirmacion)
  - `nombre = CharField(max_length=120, label='Nombre', widget=TextInput(attrs={'autocomplete': 'name'}))` — Campo nombre.
  - `correo = EmailField(max_length=254, label='Correo', widget=EmailInput(attrs={'autocomplete': 'email'}))` — Campo correo.
  - `password = CharField(strip=False, label='Contraseña', widget=PasswordInput(attrs={'autocomplete': 'new-password'}))` — Nunca se vuelve a mostrar (render_value=False).
  - `confirmacion = CharField(strip=False, label='Confirmar contraseña', widget=PasswordInput(...))` — Campo de confirmación.
  - `clean_nombre(self) -> str` — validar_nombre(); convierte DatosRegistroInvalidos en ValidationError.
  - `clean_correo(self) -> str` — Devuelve normalizar_correo(valor).
  - `clean(self) -> dict` — validar_confirmacion → add_error('confirmacion'); password_validation.validate_password(password, user=Usuario(correo=…, nombre=…)) → add_error('password').
  - `a_datos(self) -> DatosRegistro` — Arma el DatosRegistro desde cleaned_data (registrarse()).

#### `autenticacion/features/registrar_usuario/services.py`

Capa: Aplicación · Acción: mover y escribir · Traza: «control» RegistroCtr

- **DatosRegistro** _@dataclass(frozen=True)_ — Datos de entrada del caso de uso. (doc: registrar(datos))
  - `nombre: str · correo: str · password: str = field(repr=False)` — repr=False evita que la contraseña salga en logs o trazas.
- **RegistrarUsuarioService** _clase_ — Coordina reglas y persistencia del registro. (doc: RegistroCtr)
  - `__init__(self, usuarios: UsuarioManager | None = None) -> None` — self._usuarios = usuarios or get_user_model().objects.
  - `validar_correo(self, correo: str) -> None` — Lanza CorreoYaRegistrado si self._usuarios.existe_correo(correo) (validarCorreo()).
  - `registrar(self, datos: DatosRegistro) -> Usuario` — validar_nombre; validar_correo; dentro de transaction.atomic() llama a create_user (cifrarPassword + crear). IntegrityError → CorreoYaRegistrado (dos registros simultáneos).

> Mover desde application/use_cases/registrar_usuario.py.

#### `autenticacion/features/registrar_usuario/views.py`

Capa: Presentación · Acción: escribir · Traza: RegistroView (navegación CU01)

- **RegistroView** _clase(View)_ — Entrada HTTP del registro. (doc: RegistroView.iniciar() / continuar())
  - `template_name = 'autenticacion/registro.html'` — Plantilla de contrato.
  - `@method_decorator([sensitive_post_parameters('password', 'confirmacion'), csrf_protect, never_cache], name='dispatch')` — Oculta contraseñas en reportes de error, exige CSRF y evita caché.
  - `dispatch(self, request, *args, **kwargs)` — Si request.user.is_authenticated redirige a settings.LOGIN_REDIRECT_URL.
  - `get(self, request) -> HttpResponse` — iniciar(): renderiza RegistroForm() vacío.
  - `post(self, request) -> HttpResponse` — continuar(): valida el form; llama a RegistrarUsuarioService().registrar(form.a_datos()); CorreoYaRegistrado → form.add_error('correo', e.mensaje); éxito → messages.success + redirect('autenticacion:iniciar_sesion').
  - `_render(self, request, form: RegistroForm, status: int = 200) -> HttpResponse` — render(request, self.template_name, {'form': form}, status=status).

#### `autenticacion/features/registrar_usuario/urls.py`

Capa: Presentación · Acción: escribir · Traza: —

- **urlpatterns = [path('registro/', RegistroView.as_view(), name='registrar_usuario')]** _rutas_ — Nombre de contrato.

### 6.4 Sesión CU02 · A4 Sesión

#### `autenticacion/infrastructure/intentos_acceso.py`

Capa: Infraestructura · Acción: crear · Traza: CU02 3b

- **RegistroIntentos** _clase_ — Cuenta fallos por correo en la caché de Django, sin columnas nuevas. (doc: CU02 3b)
  - `PREFIJO = 'autenticacion:intentos:'` — Espacio de claves.
  - `__init__(self, cache: BaseCache | None = None) -> None` — Usa django.core.cache.cache si no recibe otra (inyectable en pruebas).
  - `_clave(self, correo: str) -> str` — PREFIJO + sha256(normalizar_correo(correo)).hexdigest(): el correo nunca queda en claro en Redis.
  - `fallos(self, correo: str) -> int` — cache.get(clave, 0).
  - `registrar_fallo(self, correo: str) -> int` — cache.add(clave, 0, timeout=MINUTOS_BLOQUEO*60) y luego cache.incr(clave). Devuelve el total.
  - `esta_bloqueado(self, correo: str) -> bool` — debe_bloquearse(self.fallos(correo)).
  - `limpiar(self, correo: str) -> None` — cache.delete(clave) tras un login correcto.

> Cuenta por correo aunque el usuario no exista: no revela qué correos están registrados.

#### `autenticacion/features/iniciar_sesion/forms.py`

Capa: Presentación · Acción: escribir · Traza: «boundary» LoginUI

- **LoginForm** _clase(forms.Form)_ — Solo formato; la verificación es del servicio. (doc: LoginUI: correo, password)
  - `correo = EmailField(max_length=254, label='Correo', widget=EmailInput(attrs={'autocomplete': 'username', 'autofocus': True}))` — Campo correo.
  - `password = CharField(strip=False, label='Contraseña', widget=PasswordInput(attrs={'autocomplete': 'current-password'}))` — Campo contraseña.
  - `clean_correo(self) -> str` — normalizar_correo(valor).

> No usar AuthenticationForm de Django: el bloqueo y los mensajes viven en el servicio.

#### `autenticacion/features/iniciar_sesion/services.py`

Capa: Aplicación · Acción: mover y escribir · Traza: «control» AutenticacionCtr

- **AutenticacionService** _clase_ — Caso de uso de acceso y salida. (doc: AutenticacionCtr: autenticar(), crearSesion(), cerrarSesion())
  - `__init__(self, intentos: RegistroIntentos | None = None) -> None` — self._intentos = intentos or RegistroIntentos().
  - `autenticar(self, request, correo: str, password: str) -> Usuario` — Si esta_bloqueado → AccesoBloqueado(MINUTOS_BLOQUEO). authenticate(request, correo=correo, password=password). None → registrar_fallo y CredencialesInvalidas. Éxito → limpiar y devolver usuario.
  - `crear_sesion(self, request, usuario: Usuario) -> None` — login(request, usuario): crea una clave de sesión nueva (evita fijación) en django_session.
  - `iniciar_sesion(self, request, correo: str, password: str) -> Usuario` — autenticar + crear_sesion; es lo que llama la vista.
  - `cerrar_sesion(self, request) -> None` — logout(request): flush() borra la fila de django_session.

> Mover desde application/use_cases/iniciar_sesion.py. cerrar_sesion.py de use_cases se descarta: la 13.2 deja cerrar_sesion solo con views y urls.

#### `autenticacion/features/iniciar_sesion/views.py`

Capa: Presentación · Acción: escribir · Traza: AutenticacionView (navegación CU02)

- **AutenticacionView** _clase(View)_ — Entrada HTTP del inicio de sesión. (doc: AutenticacionView.iniciar())
  - `template_name = 'autenticacion/login.html'` — Plantilla de contrato.
  - `@method_decorator([sensitive_post_parameters('password'), csrf_protect, never_cache], name='dispatch')` — Igual que en registro.
  - `get(self, request) -> HttpResponse` — Si ya está autenticado redirige a _url_siguiente; si no, LoginForm() y next.
  - `post(self, request) -> HttpResponse` — Form válido → AutenticacionService().iniciar_sesion(...) → redirect(_url_siguiente). CredencialesInvalidas → form.add_error(None, e.mensaje), 200. AccesoBloqueado → form.add_error(None, e.mensaje), 429.
  - `_url_siguiente(self, request) -> str` — Toma next de POST o GET; acepta solo si url_has_allowed_host_and_scheme(url, {request.get_host()}, require_https=request.is_secure()); si no, resolve_url(settings.LOGIN_REDIRECT_URL).
  - `_render(self, request, form: LoginForm, status: int = 200) -> HttpResponse` — Contexto {'form': form, 'next': …}.

#### `autenticacion/features/iniciar_sesion/urls.py`

Capa: Presentación · Acción: escribir · Traza: —

- **urlpatterns = [path('login/', AutenticacionView.as_view(), name='iniciar_sesion')]** _rutas_ — Nombre de contrato.

#### `autenticacion/features/cerrar_sesion/views.py`

Capa: Presentación · Acción: escribir · Traza: LoginUI.cerrarSesion()

- **CerrarSesionView** _clase(View)_ — Cierra la sesión solo por POST. (doc: cerrarSesion())
  - `http_method_names = ['post']` — GET responde 405 automáticamente.
  - `post(self, request) -> HttpResponse` — AutenticacionService().cerrar_sesion(request); messages.info('Sesión cerrada.'); redirect(settings.LOGOUT_REDIRECT_URL).

> Importa AutenticacionService desde ..iniciar_sesion.services (único cruce permitido entre cortes).

#### `autenticacion/features/cerrar_sesion/urls.py`

Capa: Presentación · Acción: escribir · Traza: —

- **urlpatterns = [path('logout/', CerrarSesionView.as_view(), name='cerrar_sesion')]** _rutas_ — Nombre de contrato.

### 6.5 Interfaz · A5 Interfaz

#### `inicio/templates/base.html`

Capa: Presentación · Acción: editar · Traza: Carcasa común

- **base.html** _plantilla_ — Reescribir en varias líneas legibles.
  - `{% block title %} · {% block head_extra %} · {% block content %}` — head_extra permite que cada página cargue su CSS.
  - `<main id="contenido">` — Destino del enlace 'Saltar al contenido' (accesibilidad).

#### `inicio/templates/components/navbar.html`

Capa: Presentación · Acción: editar · Traza: LoginUI.cerrarSesion()

- **navbar.html** _plantilla_ — Cambia según haya sesión.
  - `{% if user.is_authenticated %}` — Muestra user.nombre y <form method="post" action="{% url 'autenticacion:cerrar_sesion' %}">{% csrf_token %}<button>Cerrar sesión</button></form>.
  - `{% else %}` — Enlaces a autenticacion:iniciar_sesion y autenticacion:registrar_usuario.

> Nunca un <a href> para cerrar sesión: tiene que ser POST.

#### `inicio/templates/components/campo.html`

Capa: Presentación · Acción: crear · Traza: —

- **campo.html** _plantilla (include)_ — Un campo de formulario con etiqueta, ayuda y errores.
  - `with campo=form.<nombre>` — label for=campo.id_for_label; {{ campo }}; errores en <p id="{{ campo.auto_id }}-error">; aria-invalid si hay errores.

#### `inicio/templates/components/errores_formulario.html`

Capa: Presentación · Acción: crear · Traza: CU02 3a / 3b

- **errores_formulario.html** _plantilla (include)_ — form.non_field_errors en un bloque role="alert".

#### `inicio/templates/components/mensajes.html`

Capa: Presentación · Acción: editar · Traza: mensaje de éxito()

- **mensajes.html** _plantilla_ — class="mensaje mensaje--{{ message.tags }}" para dar color por tipo.

#### `inicio/templates/inicio/inicio.html`

Capa: Presentación · Acción: editar · Traza: Navegación CU01: inicio.html → RegistroView

- **inicio.html** _plantilla_ — Sin sesión: botones 'Crear cuenta' e 'Iniciar sesión'. Con sesión: saludo con user.nombre.

#### `inicio/static/css/global.css`

Capa: Presentación · Acción: editar · Traza: RNF05

- **global.css** _estilos_ — Variables de color, .boton, .boton--secundario, .campo, .campo__error, .mensaje--success/error/info, :focus-visible.

#### `autenticacion/templates/autenticacion/registro.html`

Capa: Presentación · Acción: crear · Traza: RegistroUI · 13.6

- **registro.html** _plantilla_ — extends base.html; head_extra carga autenticacion/css/autenticacion.css. (doc: RegistroUI)
  - `<form method="post" novalidate>{% csrf_token %}` — La validación la hace el servidor; novalidate evita mensajes del navegador en inglés.
  - `4 × include campo.html (nombre, correo, password, confirmacion)` — Campos de contrato.
  - `<button class="boton">Crear cuenta</button> · enlace a iniciar sesión` — Acción y alternativa.

#### `autenticacion/templates/autenticacion/login.html`

Capa: Presentación · Acción: crear · Traza: LoginUI · 13.6

- **login.html** _plantilla_ — extends base.html. (doc: LoginUI)
  - `include errores_formulario.html` — Muestra 3a y 3b.
  - `2 × include campo.html (correo, password) + <input type="hidden" name="next" value="{{ next }}">` — Campos de contrato.
  - `<button class="boton">Iniciar sesión</button> · enlace a crear cuenta` — El botón de Google no se agrega en este plan.

#### `autenticacion/static/autenticacion/css/autenticacion.css`

Capa: Presentación · Acción: crear · Traza: 13.6

- **autenticacion.css** _estilos_ — .tarjeta-acceso centrada, máx. 26rem, columna única en celular.

## 7. Pruebas

### `autenticacion/tests/conftest.py` (A0 Arquitecto)

- [x] fixture password_valida → 'Diagrama-UML-2026'
- [x] fixture crear_usuario(correo='ana@uagrm.edu.bo', nombre='Ana Pérez', password=…, **campos) → fábrica que usa get_user_model().objects.create_user
- [x] fixture cliente_csrf → Client(enforce_csrf_checks=True)
- [x] fixture autouse limpiar_cache → cache.clear() antes de cada prueba

### `autenticacion/tests/test_reglas_registro.py` (A1 Dominio)

- [x] normalizar_correo('  Ana@UAGRM.edu.BO ') == 'ana@uagrm.edu.bo'
- [x] normalizar_nombre('  Ana   Pérez ') == 'Ana Pérez'
- [x] validar_nombre('A') y un nombre de 121 caracteres lanzan DatosRegistroInvalidos con campo 'nombre'
- [x] validar_confirmacion distintas lanza; iguales no
- [x] debe_bloquearse(4) es False; debe_bloquearse(5) es True
- [x] El módulo domain no importa django (lo vigila import-linter)

### `autenticacion/tests/test_registro.py` (A3 Registro)

- [x] create_user guarda correo en minúsculas, id UUID, is_active True y password que empieza con 'pbkdf2_sha256$'
- [x] create_superuser marca is_staff e is_superuser
- [x] RegistrarUsuarioService.registrar crea el usuario
- [x] Registrar 'ANA@uagrm.edu.bo' cuando existe 'ana@uagrm.edu.bo' lanza CorreoYaRegistrado
- [x] repr(DatosRegistro) no contiene la contraseña
- [x] GET /autenticacion/registro/ → 200 con registro.html
- [x] POST válido → 302 a login, mensaje 'Cuenta creada…' y usuario en BD
- [x] POST con contraseñas distintas → 200, error en confirmacion, sin usuario
- [x] POST con '12345678' → error en password
- [x] POST con correo existente → error en correo
- [x] Usuario autenticado que abre /registro/ → 302 a LOGIN_REDIRECT_URL

### `autenticacion/tests/test_login.py` (A4 Sesión)

- [x] GET /autenticacion/login/ → 200 con login.html
- [x] POST correcto → 302 a LOGIN_REDIRECT_URL y '_auth_user_id' en la sesión
- [x] La clave de sesión cambia al iniciar sesión (sin fijación)
- [x] POST con contraseña mala → 200, 'Correo o contraseña incorrectos.' y sin sesión
- [x] Usuario inactivo → mismo mensaje genérico
- [x] Correo con mayúsculas inicia sesión
- [x] 5 fallos y el 6.º intento, aun correcto → 429 con mensaje de bloqueo
- [x] Un login correcto reinicia el contador
- [x] next='/diagramas/' se respeta; next='https://evil.example' se ignora
- [x] RegistroIntentos._clave no contiene el correo en claro

### `autenticacion/tests/test_logout.py` (A4 Sesión)

- [x] GET /autenticacion/logout/ → 405 y la sesión sigue
- [x] POST autenticado → 302 a login, sesión sin '_auth_user_id' y mensaje 'Sesión cerrada.'
- [x] POST sin token con cliente_csrf → 403
- [x] POST sin sesión → 302 a login sin error
- [x] La navbar con sesión contiene un form POST hacia cerrar_sesion

## 8. Tarjetas de tarea

### T0.1 · Iniciar git y rama base — A0 Arquitecto · Ola 0

- Depende de: nada
- Archivos (propios):
  - `Proyecto/.git`
  - `Proyecto/.gitignore`
- Pasos:
  1. git init en Proyecto/ y confirmar que .gitignore excluye venv/, .env, db.sqlite3 y staticfiles/.
  2. Revisar con git status que .env NO aparece antes del primer commit.
  3. Commit inicial 'chore: esqueleto del monolito modular'.
  4. Crear una rama por agente desde main (ver tabla de agentes).
- Listo cuando:
  - [x] git log muestra el commit inicial
  - [x] git check-ignore .env devuelve .env
- Comandos:

```powershell
git init
git add -A
git status
git commit -m "chore: esqueleto del monolito modular"
```
- Documentar en:
  - `docs/arquitectura/decisiones/ADR-004-ramas-por-agente.md`

### T0.2 · Alinear autenticacion con la 13.2 — A0 Arquitecto · Ola 0

- Depende de: T0.1
- Archivos (propios):
  - `autenticacion/application/ (sale)`
  - `autenticacion/features/*/services.py`
  - `autenticacion/domain/errores.py`
  - `autenticacion/infrastructure/models/`
  - `autenticacion/infrastructure/identidad_google.py`
- Pasos:
  1. git mv application/use_cases/registrar_usuario.py → features/registrar_usuario/services.py
  2. git mv application/use_cases/iniciar_sesion.py → features/iniciar_sesion/services.py
  3. git mv application/use_cases/gestionar_perfil.py → features/gestionar_perfil/services.py
  4. git mv application/use_cases/iniciar_sesion_social.py → features/iniciar_sesion_social/services.py
  5. git mv domain/errors.py → domain/errores.py
  6. git mv infrastructure/persistence/models/ → infrastructure/models/ y persistence/managers.py → infrastructure/models/managers.py
  7. git mv infrastructure/identity/google.py → infrastructure/identidad_google.py
  8. Retirar con git rm (con confirmación del usuario): application/ completo (incluye ports/ y use_cases/cerrar_sesion.py), infrastructure/persistence/, infrastructure/identity/.
  9. Crear vacíos con docstring: domain/reglas_acceso.py, infrastructure/intentos_acceso.py, admin.py, templates/autenticacion/{registro,login}.html, static/autenticacion/css/autenticacion.css, tests/test_*.py.
- Listo cuando:
  - [x] El árbol de autenticacion coincide con la 13.2
  - [x] manage.py check sin errores
  - [x] ruff check . sin errores
- Comandos:

```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\ruff.exe check .
```
- Documentar en:
  - `docs/arquitectura/decisiones/ADR-001-casos-de-uso-en-features.md`
  - `docs/arquitectura/estructura.md (actualizar la sección Autenticación)`

### T0.3 · conftest y fixtures compartidas — A0 Arquitecto · Ola 0

- Depende de: T0.2
- Archivos (propios):
  - `autenticacion/tests/conftest.py`
- Pasos:
  1. Escribir las cuatro fixtures del contrato de pruebas.
  2. crear_usuario importa el modelo con get_user_model() dentro de la fixture para no fallar antes de que exista.
- Listo cuando:
  - [x] pytest --collect-only no falla
- Comandos:

```powershell
.\venv\Scripts\python.exe -m pytest src/diagramador/autenticacion --collect-only -q
```

### T0.4 · Reglas para agentes y docs vacías — A0 Arquitecto · Ola 0

- Depende de: T0.1
- Archivos (propios):
  - `Proyecto/AGENTS.md`
  - `Proyecto/CLAUDE.md`
  - `docs/autenticacion/*.md`
  - `docs/bitacora-agentes.md`
- Pasos:
  1. Revisar AGENTS.md y PLAN.md generados y ajustarlos si cambió algo en T0.2.
  2. Confirmar que cada agente sabe cuáles son sus archivos.
- Listo cuando:
  - [x] Cada archivo de código tiene exactamente un dueño en PLAN.md
- Documentar en:
  - `docs/bitacora-agentes.md (primera entrada)`

### T1.1 · Reglas y errores del dominio — A1 Dominio · Ola 1

- Depende de: T0.2
- Archivos (propios):
  - `autenticacion/domain/errores.py`
  - `autenticacion/domain/reglas_registro.py`
  - `autenticacion/domain/reglas_acceso.py`
  - `autenticacion/tests/test_reglas_registro.py`
- Pasos:
  1. Escribir errores.py con las cinco clases.
  2. Escribir reglas_registro.py y reglas_acceso.py con las firmas de contrato, type hints y docstrings en español.
  3. Escribir test_reglas_registro.py (sin base de datos).
  4. Publicar primero: A2 y A3 importan estas funciones.
- Listo cuando:
  - [x] pytest test_reglas_registro.py verde
  - [x] lint-imports: 'Dominio sin Django ni infraestructura' se mantiene
- Comandos:

```powershell
.\venv\Scripts\python.exe -m pytest src/diagramador/autenticacion/tests/test_reglas_registro.py -q
.\venv\Scripts\lint-imports.exe
```
- Documentar en:
  - `docs/autenticacion/README.md (filas de dominio en la tabla de trazabilidad)`

### T2.1 · Modelo Usuario y manager — A2 Persistencia · Ola 1

- Depende de: T0.2
- Archivos (propios):
  - `autenticacion/infrastructure/models/usuario.py`
  - `autenticacion/infrastructure/models/managers.py`
  - `autenticacion/infrastructure/models/__init__.py`
  - `autenticacion/models.py`
- Pasos:
  1. Escribir UsuarioManager y Usuario con los campos de la 13.4.2.
  2. Reexportar Usuario en infrastructure/models/__init__.py y en models.py.
  3. Si A1 aún no entregó reglas_registro.py, usar las firmas de contrato y esperar su merge para generar la migración.
- Listo cuando:
  - [x] from diagramador.autenticacion.models import Usuario funciona en manage.py shell
- Comandos:

```powershell
.\venv\Scripts\python.exe manage.py shell -c "from diagramador.autenticacion.models import Usuario; print(Usuario._meta.db_table)"
```
- Documentar en:
  - `docs/autenticacion/modelo-usuario.md`
  - `docs/arquitectura/decisiones/ADR-002-usuario-propio-uuid-correo.md`

### T2.2 · Settings de acceso y caché — A2 Persistencia · Ola 1

- Depende de: T2.1
- Archivos (propios):
  - `config/settings/base.py`
  - `config/settings/dev.py`
  - `config/settings/prod.py`
  - `Proyecto/pyproject.toml (solo dependencies)`
- Pasos:
  1. Agregar AUTH_USER_MODEL, LOGIN_URL, LOGIN_REDIRECT_URL, LOGOUT_REDIRECT_URL, SESSION_COOKIE_AGE y min_length.
  2. CACHES LocMem en dev y Redis en prod.
  3. Agregar redis a dependencies.
- Listo cuando:
  - [x] manage.py check sin errores con settings.dev
- Comandos:

```powershell
.\venv\Scripts\python.exe manage.py check
```

### T2.3 · Migración 0001 y admin — A2 Persistencia · Ola 1

- Depende de: T2.2, T1.1
- Archivos (propios):
  - `autenticacion/migrations/0001_initial.py`
  - `autenticacion/admin.py`
- Pasos:
  1. Confirmar que no existe db.sqlite3 (si existe, avisar antes de borrar).
  2. makemigrations autenticacion y revisar a mano el archivo.
  3. migrate en SQLite y createsuperuser de prueba.
  4. Escribir admin.py y entrar a /admin/.
- Listo cuando:
  - [x] 0001 crea autenticacion_usuario con id UUID y columna activo
  - [x] Superusuario entra a /admin/ con correo
  - [x] makemigrations --check sin cambios pendientes
- Comandos:

```powershell
.\venv\Scripts\python.exe manage.py makemigrations autenticacion
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py createsuperuser
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```
- Documentar en:
  - `docs/autenticacion/modelo-usuario.md (tablas creadas y columnas extra de Django)`

### T5.1 · Carcasa de inicio y componentes — A5 Interfaz · Ola 1

- Depende de: T0.2
- Archivos (propios):
  - `inicio/templates/base.html`
  - `inicio/templates/components/navbar.html`
  - `inicio/templates/components/campo.html`
  - `inicio/templates/components/errores_formulario.html`
  - `inicio/templates/components/mensajes.html`
  - `inicio/templates/inicio/inicio.html`
  - `inicio/static/css/global.css`
- Pasos:
  1. Reescribir base.html legible con block head_extra y enlace 'Saltar al contenido'.
  2. navbar con y sin sesión (logout por POST).
  3. Componentes campo y errores_formulario.
  4. Estilos globales con foco visible y colores de mensajes.
- Listo cuando:
  - [x] / se ve con botones de acceso
  - [x] Tab recorre la navbar con foco visible
- Comandos:

```powershell
.\venv\Scripts\python.exe manage.py runserver
```
- Documentar en:
  - `docs/autenticacion/interfaz.md`

### T5.2 · Plantillas de registro y login — A5 Interfaz · Ola 1

- Depende de: T5.1
- Archivos (propios):
  - `autenticacion/templates/autenticacion/registro.html`
  - `autenticacion/templates/autenticacion/login.html`
  - `autenticacion/static/autenticacion/css/autenticacion.css`
- Pasos:
  1. Usar solo el contexto de contrato (form, next).
  2. Probar con un form de Django falso en manage.py shell si las vistas aún no existen.
- Listo cuando:
  - [x] Se ven bien a 400 px de ancho
  - [x] Cada input tiene label asociado
- Documentar en:
  - `docs/autenticacion/interfaz.md (capturas cuando A3/A4 terminen)`

### T3.1 · Servicio y formulario de registro — A3 Registro · Ola 2

- Depende de: T1.1, T2.3
- Archivos (propios):
  - `autenticacion/features/registrar_usuario/services.py`
  - `autenticacion/features/registrar_usuario/forms.py`
- Pasos:
  1. DatosRegistro y RegistrarUsuarioService con las firmas de contrato.
  2. RegistroForm con clean_nombre, clean_correo, clean y a_datos.
- Listo cuando:
  - [x] Pruebas de servicio de test_registro.py verdes
- Comandos:

```powershell
.\venv\Scripts\python.exe -m pytest src/diagramador/autenticacion/tests/test_registro.py -q
```
- Documentar en:
  - `docs/autenticacion/CU01-registrar-usuario.md`

### T3.2 · Vista y ruta de registro — A3 Registro · Ola 2

- Depende de: T3.1, T5.2
- Archivos (propios):
  - `autenticacion/features/registrar_usuario/views.py`
  - `autenticacion/features/registrar_usuario/urls.py`
  - `autenticacion/tests/test_registro.py`
- Pasos:
  1. RegistroView con get, post y _render.
  2. urls con el nombre de contrato.
  3. Completar los 11 casos de test_registro.py.
- Listo cuando:
  - [x] test_registro.py verde completo
  - [x] Registro manual en el navegador termina en login con mensaje
- Comandos:

```powershell
.\venv\Scripts\python.exe -m pytest src/diagramador/autenticacion/tests/test_registro.py -q
```
- Documentar en:
  - `docs/autenticacion/CU01-registrar-usuario.md (evidencia: salida de pytest y captura)`

### T4.1 · Contador de intentos — A4 Sesión · Ola 2

- Depende de: T1.1, T2.2
- Archivos (propios):
  - `autenticacion/infrastructure/intentos_acceso.py`
- Pasos:
  1. RegistroIntentos con caché inyectable y clave con sha256.
- Listo cuando:
  - [x] Casos de RegistroIntentos en test_login.py verdes
- Documentar en:
  - `docs/arquitectura/decisiones/ADR-003-bloqueo-por-intentos-en-cache.md`

### T4.2 · Iniciar sesión — A4 Sesión · Ola 2

- Depende de: T4.1, T2.3, T5.2
- Archivos (propios):
  - `autenticacion/features/iniciar_sesion/forms.py`
  - `autenticacion/features/iniciar_sesion/services.py`
  - `autenticacion/features/iniciar_sesion/views.py`
  - `autenticacion/features/iniciar_sesion/urls.py`
  - `autenticacion/tests/test_login.py`
- Pasos:
  1. LoginForm, AutenticacionService y AutenticacionView según contrato.
  2. Completar los 10 casos de test_login.py.
- Listo cuando:
  - [x] test_login.py verde
  - [x] El sexto intento muestra el bloqueo
- Comandos:

```powershell
.\venv\Scripts\python.exe -m pytest src/diagramador/autenticacion/tests/test_login.py -q
```
- Documentar en:
  - `docs/autenticacion/CU02-iniciar-cerrar-sesion.md`

### T4.3 · Cerrar sesión — A4 Sesión · Ola 2

- Depende de: T4.2, T5.1
- Archivos (propios):
  - `autenticacion/features/cerrar_sesion/views.py`
  - `autenticacion/features/cerrar_sesion/urls.py`
  - `autenticacion/tests/test_logout.py`
- Pasos:
  1. CerrarSesionView solo POST.
  2. Completar los 5 casos de test_logout.py.
- Listo cuando:
  - [x] test_logout.py verde
  - [x] GET a /logout/ da 405
- Comandos:

```powershell
.\venv\Scripts\python.exe -m pytest src/diagramador/autenticacion/tests/test_logout.py -q
```
- Documentar en:
  - `docs/autenticacion/CU02-iniciar-cerrar-sesion.md (sección Cerrar sesión)`

### T6.1 · Unir ramas y contratos de import-linter — A6 QA e integración · Ola 3

- Depende de: T3.2, T4.3, T5.2
- Archivos (propios):
  - `Proyecto/pyproject.toml ([tool.importlinter])`
- Pasos:
  1. Merge en orden: A1, A2, A5, A3, A4.
  2. Agregar contrato forbidden: diagramador.autenticacion no importa diagramas, colaboracion, asistente_ia, intercambio_xmi, generacion ni bitacora.
  3. Correr todas las verificaciones.
- Listo cuando:
  - [x] check, ruff, lint-imports y pytest de autenticacion en verde
  - [x] makemigrations --check sin cambios
- Comandos:

```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\ruff.exe check .
.\venv\Scripts\lint-imports.exe
.\venv\Scripts\python.exe -m pytest src/diagramador/autenticacion -q
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```
- Documentar en:
  - `docs/bitacora-agentes.md`

### T6.2 · Prueba manual de punta a punta — A6 QA e integración · Ola 3

- Depende de: T6.1
- Pasos:
  1. Crear cuenta desde /.
  2. Probar correo repetido y contraseñas distintas.
  3. Iniciar sesión, ver el nombre en la navbar y cerrar sesión.
  4. Fallar 5 veces y comprobar el bloqueo.
  5. Tomar capturas para el Anexo B y el manual (15.2).
- Listo cuando:
  - [x] Los 6 mensajes de contrato aparecen tal cual
- Comandos:

```powershell
.\venv\Scripts\python.exe manage.py runserver
```
- Documentar en:
  - `docs/autenticacion/README.md (estado: hecho)`
  - `Capturas en docs/autenticacion/capturas/`

### T6.3 · Cierre de documentación — A6 QA e integración · Ola 3

- Depende de: T6.2
- Archivos (propios):
  - `docs/autenticacion/cambios-documentacion-v3.md`
- Pasos:
  1. Listar los cambios a llevar a documentacion.md (ver sección Cambios a la doc).
  2. Migrar a Supabase solo con confirmación explícita del usuario y activar RLS en las tablas nuevas.
- Listo cuando:
  - [x] Cada CU del README tiene archivos, pruebas y evidencia
- Documentar en:
  - `docs/autenticacion/cambios-documentacion-v3.md`

## 9. Documentación en docs/

| Archivo | Responsable | Cuándo | Contenido |
|---|---|---|---|
| `Proyecto/AGENTS.md` | A0 | Ola 0 | Reglas para cualquier agente: lectura obligatoria, propiedad de archivos, ramas, verificaciones y seguridad. |
| `Proyecto/CLAUDE.md` | A0 | Ola 0 | Una línea: leer AGENTS.md. |
| `docs/autenticacion/PLAN.md` | A0 | Ola 0 | Este plan, archivo por archivo. |
| `docs/autenticacion/README.md` | Todos | Al cerrar cada tarea | Tabla de trazabilidad CU → clase del análisis → archivo → prueba → estado. |
| `docs/bitacora-agentes.md` | Todos | Al cerrar cada tarea | Entrada con fecha, agente, tarea, archivos, pruebas, decisiones y siguiente paso. Solo agregar, nunca reescribir. |
| `docs/autenticacion/modelo-usuario.md` | A2 | T2.1, T2.3 | Campos, tabla, columnas extra de Django, migración y RLS pendiente. |
| `docs/autenticacion/CU01-registrar-usuario.md` | A3 | T3.1, T3.2 | Mapeo RegistroUI/RegistroCtr/Usuario → código, flujos cubiertos y evidencia. |
| `docs/autenticacion/CU02-iniciar-cerrar-sesion.md` | A4 | T4.2, T4.3 | Mapeo LoginUI/AutenticacionCtr/Sesion → código, bloqueo y evidencia. |
| `docs/autenticacion/interfaz.md` | A5 | T5.1, T5.2 | Pantallas, componentes, accesibilidad y capturas. |
| `docs/arquitectura/decisiones/ADR-00N-*.md` | A0, A2, A4 | Según la tarea | Contexto, decisión, alternativas y consecuencias (una página). |
| `docs/autenticacion/cambios-documentacion-v3.md` | A6 | T6.3 | Cambios exactos para llevar a documentacion.md de OneDrive. |

## 10. Cambios a llevar a documentacion.md (OneDrive)

- [ ] 13.2: agregar domain/reglas_acceso.py, infrastructure/intentos_acceso.py y tests/conftest.py al árbol de autenticacion.
- [ ] 13.2: aclarar que cerrar_sesion/ usa AutenticacionService de iniciar_sesion/services.py.
- [ ] 13.4.2: autenticacion_usuario suma last_login, is_superuser e is_staff (columnas de Django) y las tablas autenticacion_usuario_groups y autenticacion_usuario_user_permissions.
- [ ] 12.3 / 13.4: la entidad Sesion se realiza con la tabla django_session (session_key = clave, expire_date = expira).
- [ ] 11.5 CU02 3b: precisar 5 intentos por correo y 15 minutos de bloqueo, con contador en caché (Redis en producción).
- [ ] 13.6: el botón «Continuar con Google» queda para la siguiente iteración.
- [ ] README: Django 6.1.2 es la versión usada; decidir si se documenta 6.1 o se baja a 5.2 LTS.

## 11. Fuera de alcance

- Continuar con Google (iniciar_sesion_social, CuentaExterna, identidad_google.py): flujos 2a y 2b de CU02.
- Gestionar perfil (CU03).
- Recuperar contraseña, verificar correo y doble factor.
- Migrar a Supabase sin confirmación del usuario.
