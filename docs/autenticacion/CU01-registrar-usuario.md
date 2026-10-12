# CU01 · Registrar usuario

Responsable: A3 Registro. Completar al cerrar cada tarea.

## Registrar usuario — `/autenticacion/registro/`

### Del análisis al código

| Capa | Análisis | Código |
|---|---|---|
| Frontera | RegistroUI | registro.html + RegistroForm |
| Vista | RegistroView | RegistroView.get / post |
| Control | RegistroCtr | RegistrarUsuarioService |
| Entidad | Usuario | Usuario + UsuarioManager |

### Flujos cubiertos

- [ ] 4a · Faltan datos o no coinciden: 200 con errores en los campos, no se crea nada.
- [ ] 4 · Contraseña débil (validadores de Django): error en password.
- [ ] 5a · Correo existente: error en correo con enlace a iniciar sesión.
- [ ] Usuario ya autenticado entra a /registro/: redirige a LOGIN_REDIRECT_URL.

### Decisiones

- (pendiente)

### Evidencia

- Salida de pytest:
- Captura:
