# CU02 · Iniciar y cerrar sesión

Responsable: A4 Sesión. Completar al cerrar cada tarea.

## Iniciar sesión — `/autenticacion/login/`

### Del análisis al código

| Capa | Análisis | Código |
|---|---|---|
| Frontera | LoginUI | login.html + LoginForm |
| Vista | AutenticacionView | AutenticacionView.get / post |
| Control | AutenticacionCtr | AutenticacionService |
| Entidad | Usuario · Sesion | Usuario + django_session + RegistroIntentos |

### Flujos cubiertos

- [ ] 3a · Credenciales incorrectas: mensaje genérico, sin decir qué dato falló; suma un intento.
- [ ] 3b · Cinco fallos seguidos con el mismo correo: 429 y aviso de 15 minutos, aunque la contraseña sea correcta.
- [ ] Cuenta inactiva: mismo mensaje genérico que 3a.
- [ ] next externo (https://otro-sitio): se ignora y se usa LOGIN_REDIRECT_URL.
- [ ] 2a/2b · Continuar con Google: fuera de alcance de este plan.

### Decisiones

- (pendiente)

### Evidencia

- Salida de pytest:
- Captura:

## Cerrar sesión — `/autenticacion/logout/`

### Del análisis al código

| Capa | Análisis | Código |
|---|---|---|
| Frontera | LoginUI.cerrarSesion() | Botón POST en navbar.html |
| Vista | AutenticacionView | CerrarSesionView.post |
| Control | AutenticacionCtr | AutenticacionService.cerrar_sesion |
| Entidad | Sesion | django_session |

### Flujos cubiertos

- [ ] GET a /logout/: 405, nunca cierra sesión (evita cierres por enlaces o imágenes).
- [ ] POST sin token CSRF: 403.
- [ ] Visitante sin sesión hace POST: también redirige al login, sin error.

### Decisiones

- (pendiente)

### Evidencia

- Salida de pytest:
- Captura:
