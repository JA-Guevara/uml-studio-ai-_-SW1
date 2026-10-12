# Autenticación (PAQ-01)

Trazabilidad entre el análisis (documentación v3) y el código. Cada agente actualiza sus filas al cerrar su tarea.

| CU | Clase del análisis | Código | Archivo | Prueba | Estado |
|---|---|---|---|---|---|
| CU01 | RegistroUI | registro.html + RegistroForm | `templates/autenticacion/registro.html` | test_registro.py | Pendiente |
| CU01 | RegistroView | RegistroView.get / post | `features/registrar_usuario/views.py` | test_registro.py | Pendiente |
| CU01 | RegistroCtr | RegistrarUsuarioService | `features/registrar_usuario/services.py` | test_registro.py | Pendiente |
| CU01 | Usuario | Usuario + UsuarioManager | `infrastructure/models/usuario.py` | test_registro.py | Pendiente |
| CU02 | LoginUI | login.html + LoginForm | `templates/autenticacion/login.html` | test_login.py | Pendiente |
| CU02 | AutenticacionView | AutenticacionView.get / post | `features/iniciar_sesion/views.py` | test_login.py | Pendiente |
| CU02 | AutenticacionCtr | AutenticacionService | `features/iniciar_sesion/services.py` | test_login.py | Pendiente |
| CU02 | Usuario · Sesion | Usuario + django_session + RegistroIntentos | `infrastructure/intentos_acceso.py` | test_login.py | Pendiente |
| CU02 | LoginUI.cerrarSesion() | Botón POST en navbar.html | `inicio/templates/components/navbar.html` | test_logout.py | Pendiente |
| CU02 | AutenticacionView | CerrarSesionView.post | `features/cerrar_sesion/views.py` | test_logout.py | Pendiente |
| CU02 | AutenticacionCtr | AutenticacionService.cerrar_sesion | `features/iniciar_sesion/services.py` | test_logout.py | Pendiente |
| CU02 | Sesion | django_session | `django.contrib.sessions` | test_logout.py | Pendiente |
| — | Reglas de dominio | reglas_registro, reglas_acceso, errores | `domain/` | test_reglas_registro.py | Hecho |
