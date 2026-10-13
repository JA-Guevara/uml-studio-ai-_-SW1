# CU01 · Registrar usuario

Responsable: A3 Registro (T3.1, T3.2).

## Registrar usuario — `/autenticacion/registro/`

### Del análisis al código

| Capa | Análisis | Código |
|---|---|---|
| Frontera | RegistroUI | `templates/autenticacion/registro.html` + `RegistroForm` (`features/registrar_usuario/forms.py`) |
| Vista | RegistroView | `features/registrar_usuario/views.py` |
| Control | RegistroCtr | `RegistrarUsuarioService` (`features/registrar_usuario/services.py`) |
| Entidad | Usuario | `infrastructure/models/usuario.py` + `UsuarioManager` |

### Flujos cubiertos

- [x] Principal · GET muestra form vacío; POST válido crea la cuenta y redirige a login con mensaje "Cuenta creada. Ya puedes iniciar sesión."
- [x] 4a · Faltan datos o no coinciden: 200 con errores en los campos, no se crea nada.
- [x] 4 · Contraseña débil (validadores de Django): error en password ('12345678' rechazado).
- [x] 5a · Correo existente: error en correo "Ese correo ya está registrado."
- [x] Usuario ya autenticado entra a /registro/: redirige a LOGIN_REDIRECT_URL (`inicio:inicio`).

### Decisiones

- `DatosRegistro` es frozen con `password=field(repr=False)`: la clave nunca aparece en logs.
- `registrar()` envuelve `create_user` en `transaction.atomic()` y traduce `IntegrityError` a `CorreoYaRegistrado` (dos altas simultáneas).
- `sensitive_post_parameters` + `csrf_protect` + `never_cache` en el dispatch.
- El servicio acepta `usuarios` inyectable para pruebas; por defecto `get_user_model().objects`.

### Evidencia

- `pytest src/diagramador/autenticacion/tests/test_registro.py` → 11 passed (suite completa de módulo: 36 passed, 2026-10-12).
- Servidor real (runserver 127.0.0.1:8765, 2026-10-12): registro desde el navegador HTTP crea la cuenta y muestra "Cuenta creada. Ya puedes iniciar sesión."; correo repetido y contraseñas distintas muestran sus mensajes de campo.
- Captura: pendiente para el usuario.
