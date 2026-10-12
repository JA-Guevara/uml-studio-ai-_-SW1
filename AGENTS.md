# AGENTS.md — reglas para cualquier agente (Claude, Codex, Copilot u otro)

Proyecto: Diagramador UML colaborativo (Django). Módulo en curso: PAQ-01 Autenticación.

## Antes de escribir código
1. Lee `docs/autenticacion/PLAN.md` completo y busca tu tarjeta (T0.x … T6.x).
2. Lee las últimas entradas de `docs/bitacora-agentes.md`.
3. Trabaja en tu rama (`feat/a3-registro`, etc.). Nunca en `main`, salvo A6.

## Reglas
- **Propiedad única**: solo editas los archivos de tu tarjeta. Si necesitas otro, anótalo en la bitácora y avisa a su dueño.
- **Contratos**: no cambies nombres de rutas, plantillas, contexto, mensajes ni firmas públicas de la sección 4 del plan.
- `domain/` es Python puro: no importa Django, `config` ni `infrastructure` (lo vigila import-linter).
- Casos de uso en `features/<caso>/services.py` (documentación 13.2). No crear `application/`.
- Python 3.12, type hints, docstrings y nombres en español, sin abreviaturas raras.
- Django 6.1: cerrar sesión solo por POST con CSRF.

## Seguridad
- Nunca escribas credenciales, claves o `DATABASE_URL` en código, pruebas, docs ni mensajes de commit. Usa `.env` (fuera de git).
- No imprimas variables de entorno en la salida.
- No ejecutes `migrate` contra Supabase. Solo SQLite con `settings.dev`. Producción la migra A6 con confirmación del usuario.
- No borres archivos sin confirmación del usuario.

## Antes de entregar (definición de hecho)
```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\ruff.exe check .
.\venv\Scripts\lint-imports.exe
.\venv\Scripts\python.exe -m pytest src/diagramador/autenticacion -q
```
- Todo en verde.
- Actualizaste el documento de tu tarjeta en `docs/` y agregaste tu entrada en `docs/bitacora-agentes.md`.
- Commits pequeños con prefijo del agente: `[A3] registro: vista y ruta`.
