# Cambios para documentacion.md v3

Responsable: A6 QA e integración.

- [ ] 13.2: agregar domain/reglas_acceso.py, infrastructure/intentos_acceso.py y tests/conftest.py al árbol de autenticacion.
- [ ] 13.2: aclarar que cerrar_sesion/ usa AutenticacionService de iniciar_sesion/services.py.
- [ ] 13.4.2: autenticacion_usuario suma last_login, is_superuser e is_staff (columnas de Django) y las tablas autenticacion_usuario_groups y autenticacion_usuario_user_permissions.
- [ ] 12.3 / 13.4: la entidad Sesion se realiza con la tabla django_session (session_key = clave, expire_date = expira).
- [ ] 11.5 CU02 3b: precisar 5 intentos por correo y 15 minutos de bloqueo, con contador en caché (Redis en producción).
- [ ] 13.6: el botón «Continuar con Google» queda para la siguiente iteración.
- [ ] README: Django 6.1.2 es la versión usada; decidir si se documenta 6.1 o se baja a 5.2 LTS.
