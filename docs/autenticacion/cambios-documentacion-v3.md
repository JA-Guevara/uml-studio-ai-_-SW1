# Cambios para documentacion.md v3

Responsable: A6 QA e integración (T6.3).

Los cambios están listados y verificados contra el código el 2026-10-12.
Pendientes de aplicar en el archivo `documentacion.md` de OneDrive (lo hace el usuario).

- [ ] 13.2: agregar domain/reglas_acceso.py, infrastructure/intentos_acceso.py y tests/conftest.py al árbol de autenticacion.
- [ ] 13.2: aclarar que cerrar_sesion/ usa AutenticacionService de iniciar_sesion/services.py.
- [ ] 13.4.2: autenticacion_usuario suma last_login, is_superuser e is_staff (columnas de Django) y las tablas autenticacion_usuario_groups y autenticacion_usuario_user_permissions.
- [ ] 12.3 / 13.4: la entidad Sesion se realiza con la tabla django_session (session_key = clave, expire_date = expira).
- [ ] 11.5 CU02 3b: precisar 5 intentos por correo y 15 minutos de bloqueo, con contador en caché (Redis en producción).
- [ ] 13.6: el botón «Continuar con Google» queda para la siguiente iteración.
- [ ] README: Django 6.1.2 es la versión usada; decidir si se documenta 6.1 o se baja a 5.2 LTS.

## Verificación contra el código (2026-10-12)

| Cambio | Evidencia en el código |
|---|---|
| Árbol 13.2 | `domain/reglas_acceso.py`, `infrastructure/intentos_acceso.py`, `tests/conftest.py` existen y se usan |
| cerrar_sesion | `features/cerrar_sesion/views.py` importa `..iniciar_sesion.services` |
| Columnas Django | `migrations/0001_initial.py` incluye last_login, is_superuser, is_staff y las dos M2M |
| Sesion | `AutenticacionService.crear_sesion/cerrar_sesion` usan login/logout sobre django_session |
| Bloqueo | `reglas_acceso.MAX_INTENTOS_FALLIDOS = 5`, `MINUTOS_BLOQUEO = 15`, caché Redis en prod.py |
| Google | `features/iniciar_sesion_social/` e `identidad_google.py` quedaron como marcadores |
| Django | venv con 6.1.2; pyproject admite `Django>=5.2,<7` |

## Supabase

- No se ejecutó migrate contra Supabase (prohibido sin confirmación del usuario).
- RLS pendiente: activar en `autenticacion_usuario` y tablas M2M cuando se migre.
