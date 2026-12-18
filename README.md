# UML Studio AI · Diagramador UML 2.5 Colaborativo

Herramienta CASE web colaborativa para diseñar diagramas de clases UML 2.5 en equipo, asistida por IA híbrida (Ollama local / Gemini con rotación automática ante 429), intercambio XMI 1.1 y 2.1 editable con Enterprise Architect y generación coordinada de **Backend Spring Boot 3.3.5** + **App Móvil Flutter 3 (ThemeV2, SQLite offline y voz)**.

Monolito modular en Django 6 (ASGI/Channels + PostgreSQL + Redis + 14 contratos `import-linter`). Documentación completa: [`docs/DOCUMENTACION.md`](docs/DOCUMENTACION.md) · Reglas de trabajo: [`AGENTS.md`](AGENTS.md).

## Módulos activos
| Paquete | App | Funcionalidades |
|---|---|---|
| PAQ-00 | `inicio` | Landing, dashboard, panel de administración (`/administracion/`), `/ping/` y Ficha de Entrega QR (`/ficha-qr/`) |
| PAQ-01 | `autenticacion` | Registro, inicio/cierre de sesión, cambio de contraseña, bloqueo por 5 intentos y gestión de usuarios/roles |
| PAQ-02 | `diagramas` | Lienzo UML 2.5 interactivo (edición inline estilo StarUML, conectores ortogonales, 4 plantillas), validador QA, versiones/diff y SVG/PNG |
| PAQ-03 | `colaboracion` | Roles Propietario/Editor/Lector, invitaciones SMTP/token, enlaces con QR, campanita en tiempo real (`/ws/notificaciones/`), bloqueos Redis TTL y cursores/resaltadores con color por colaborador |
| PAQ-04 | `asistente_ia` | Chat dual (Mi IA privado y equipo con `@IA`), propuestas confirmables, RAG vectorial (`pgvector`/coseno), voz, foto manuscrita → UML y avisos proactivos |
| PAQ-05 | `intercambio_xmi` | Exportación/importación XMI 1.1 (`UML_EA.DTD`) y XMI 2.1 (UML 2.5) ida y vuelta verificada en Enterprise Architect 15.1 |
| PAQ-06 | `generacion` | Editor visual Flutter ThemeV2 (WCAG + vista previa móvil), explorador de código y ZIPs listos para ejecutar (Spring Boot 3 + Flutter 3 offline/voz + puente Ollama) |
| PAQ-07 | `bitacora` | Auditoría en tiempo real sobre Redis Streams con respaldo automático en PostgreSQL y aportes por integrante |
| PAQ-08 | `movil` | API REST `/api/movil/v1/` (`django-ninja` + Swagger + Bearer Token SHA-256) y WebSockets autenticados por token para app móvil compañera |

## Arranque en Windows / Servidor
```powershell
.\venv\Scripts\python.exe -m pip install -e .
# Completar .env a partir de .env.example (DATABASE_URL, REDIS_URL, DJANGO_SECRET_KEY y configuración de IA)
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py collectstatic --noinput
.\venv\Scripts\python.exe -m daphne -b 0.0.0.0 -p 8000 diagramador.config.asgi:application
```

## Despliegue en producción
`deploy/nginx/diagramador.conf` y `deploy/systemd/diagramador.service` contienen las plantillas listas para AWS EC2 + Nginx + Daphne (`DJANGO_SETTINGS_MODULE=diagramador.config.settings.prod`).
Los modelos y servidores de IA local (Ollama, Whisper) corren fuera del proyecto, en la carpeta hermana `..\ia-local`, y se conectan solo por variables de entorno en `.env`.
