# Diagramador UML 2.5 Colaborativo

Herramienta CASE web colaborativa para diseñar diagramas de clases UML 2.5 en equipo, asistida por IA externa (local Ollama/LM Studio/Whisper o Gemini con rotación 429), intercambio XMI 1.1 con Enterprise Architect y generación coordinada de **Backend Spring Boot 3** + **App Móvil Flutter 3 (ThemeV2, offline y voz)**.

Monolito modular en Django 6 (ASGI/Channels + PostgreSQL + Redis). Documentación completa: [`docs/DOCUMENTACION.md`](docs/DOCUMENTACION.md) · Reglas de trabajo: [`AGENTS.md`](AGENTS.md).

## Módulos activos
| Paquete | App | Funcionalidades |
|---|---|---|
| PAQ-00 | `inicio` | Landing, dashboard, latencia `/ping/` y Ficha de Entrega QR (`/ficha-qr/`) |
| PAQ-01 | `autenticacion` | Registro, inicio/cierre de sesión y bloqueo por intentos fallidos |
| PAQ-02 | `diagramas` | Lienzo UML 2.5, 4 plantillas, reglas de negocio en métodos, validador QA, versiones/diff y SVG/PNG |
| PAQ-03 | `colaboracion` | Roles Editor/Lector, invitaciones, enlaces compartidos con vencimiento y QR, bloqueos Redis TTL y WebSockets |
| PAQ-04 | `asistente_ia` | Chat colaborativo, propuestas confirmables, RAG vectorial, voz (Whisper/navegador), foto → UML y avisos proactivos |
| PAQ-05 | `intercambio_xmi` | Exportación/importación XMI 1.1 sin pérdida compatible con Enterprise Architect |
| PAQ-06 | `generacion` | Editor visual Flutter ThemeV2 (WCAG + vista previa móvil), explorador de código y ZIPs Spring Boot + Flutter |
| PAQ-07 | `bitacora` | Auditoría en tiempo real sobre Redis Streams con respaldo automático en PostgreSQL |

## Arranque en Windows / Servidor
```powershell
.\venv\Scripts\python.exe -m pip install -e .
# Completar .env a partir de .env.example (DATABASE_URL, REDIS_URL, DJANGO_SECRET_KEY y URLs externas de IA)
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py collectstatic --noinput
.\venv\Scripts\daphne.exe -b 0.0.0.0 -p 8000 diagramador.config.asgi:application
```

## Despliegue en producción
`deploy/nginx/diagramador.conf` y `deploy/systemd/diagramador.service` contienen las plantillas listas para AWS EC2 + Nginx + Daphne (`DJANGO_SETTINGS_MODULE=diagramador.config.settings.prod`).
Los modelos y servidores de IA (Ollama, LM Studio, Whisper) corren fuera del proyecto, en la carpeta hermana `..\ia-local`, y se conectan solo por variables de entorno en `.env`.
