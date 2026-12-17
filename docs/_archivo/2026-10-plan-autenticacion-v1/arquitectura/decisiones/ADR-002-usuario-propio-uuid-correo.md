# ADR-002 · Usuario propio con UUID y login por correo

- Estado: aceptada
- Fecha: 2026-10-12
- Autor (agente): A2 Persistencia (T2.1)

## Contexto

El sistema necesita cuentas propias (CU01/CU02). La doc 13.4.2 define la tabla
`autenticacion_usuario` con id UUID, nombre y correo; el login es por correo y
contraseña. `AUTH_USER_MODEL` debe fijarse antes del primer migrate.

## Decisión

Modelo `Usuario(AbstractBaseUser, PermissionsMixin)` en
`autenticacion/infrastructure/models/usuario.py`, reexportado desde
`autenticacion/models.py`. `USERNAME_FIELD = 'correo'`, `id` UUID y columna
`activo` para `is_active`. Manager propio (`UsuarioManager`) que normaliza el
correo con las reglas del dominio y expone `create_user`, `create_superuser`,
`get_by_natural_key` y `existe_correo`. `AUTH_USER_MODEL = 'autenticacion.Usuario'`.

## Alternativas consideradas

- `AbstractUser` con username: obligaría a un campo extra y contradice la 13.4.2.
- Tabla `auth_user` por defecto: sin nombre ni UUID y con login por username.
- Correo como PK natural: impide reutilizar un correo tras eliminar una cuenta.

## Consecuencias

- Migraciones propias de `autenticacion`; `django_session` sigue siendo la entidad Sesion.
- El admin usa `correo`/`nombre` en lugar de `username`.
- Cambiar `AUTH_USER_MODEL` después de migrate exigiría recrear la base; se fijó antes.
