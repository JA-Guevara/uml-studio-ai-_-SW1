# Modelo Usuario

Responsable: A2 Persistencia (T2.1, T2.3).

## Campos

| Campo | Tipo | Restricción | Origen doc |
|---|---|---|---|
| id | UUIDField | primary key, default uuid4, no editable | 13.4.2 |
| nombre | CharField(120) | verbose_name 'nombre' | 13.4.2 |
| correo | EmailField(254) | unique; USERNAME_FIELD y EMAIL_FIELD | 13.4.2 |
| is_active | BooleanField | db_column 'activo' (Django lo llama is_active) | 13.4.2 |
| is_staff | BooleanField | acceso al admin | Django |
| fecha_registro | DateTimeField | default timezone.now, no editable | 13.4.2 |
| password | CharField(128) | AbstractBaseUser; PBKDF2 con set_password | Django |
| last_login | DateTimeField | AbstractBaseUser | Django |
| is_superuser | BooleanField | PermissionsMixin | Django |
| groups / user_permissions | ManyToMany | PermissionsMixin → autenticacion_usuario_groups y autenticacion_usuario_user_permissions | Django |

- `objects = UsuarioManager()` con `use_in_migrations = True`.
- `clean()` normaliza correo (minúsculas) y nombre (espacios).
- `get_by_natural_key` busca por correo normalizado: el login acepta mayúsculas.
- `create_user(correo, nombre, password)` y `create_superuser(...)` cifran con `set_password`.
- `existe_correo(correo)` lo usa RegistrarUsuarioService (CU01).

## Migración 0001

- `autenticacion/migrations/0001_initial.py` (generada 2026-10-12, Django 6.1.2).
- Tablas creadas: `autenticacion_usuario` (PK id UUID, columna `activo`), más
  `autenticacion_usuario_groups` y `autenticacion_usuario_user_permissions` de PermissionsMixin.
- Tablas de Django incluidas: `django_session` (entidad Sesion), `auth_*`, `admin_logentry`.
- Verificada a mano; `makemigrations --check --dry-run` sin cambios pendientes.

## RLS en Supabase

Pendiente: lo activa A6 con confirmación del usuario. No ejecutar migrate contra Supabase.
