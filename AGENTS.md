# AGENTS.md — reglas para trabajar en el proyecto (personas, Claude, Codex u otro agente)

Proyecto: Diagramador UML colaborativo · monolito modular en Django · IA local como único servicio externo.

## Antes de escribir código
1. Lee `docs/README.md` y, en orden, `docs/02-arquitectura.md`, `docs/03-estructura-del-proyecto.md` y `docs/05-plan-de-migracion.md`.
2. Ubica la fase y el caso de uso en el que trabajas.
3. Revisa las últimas entradas de `docs/bitacora.md`.

## Dónde va cada cosa
| Qué | Dónde |
|---|---|
| Regla del negocio | `<app>/domain/` (Python puro) |
| Caso de uso | `<app>/features/<caso>/services.py` |
| Ruta, vista, formulario, consumer | `<app>/features/<caso>/` |
| Tabla (ORM) | `<app>/infrastructure/models/` (y se reexporta en `<app>/models.py`) |
| Servicio externo (IA) | `asistente_ia/infrastructure/` y **solo** se elige en `asistente_ia/contenedor.py` |
| Lo que otra app puede usar | `<app>/api.py` |
| Plantillas · estáticos | `<app>/templates/<app>/` · `<app>/static/<app>/` |

## Las 5 reglas (las vigila import-linter)
1. La vista solo llama a su `services.py`.
2. `services.py` usa el ORM de su propia app; lo externo entra por un puerto de `domain/puertos.py`.
3. La IA externa solo se importa en `asistente_ia/contenedor.py`.
4. Una app solo importa `otra_app.api`.
5. `domain/` no importa Django.

## Interfaz
- HTMX y Alpine se sirven desde `inicio/static/vendor/`, nunca desde un CDN. En `base.html`, `alpine.min.js` va al final.
- Colores solo con los tokens `--color-*` de `global.css`.
- Toasts para avisos, modal de confirmación antes de acciones destructivas y estado de carga en cada acción.
- Los formularios funcionan sin JavaScript.

## Seguridad
- Nunca escribas credenciales, claves ni `DATABASE_URL` en código, pruebas, docs ni commits. Todo va en `.env`, que está fuera de git.
- No imprimas variables de entorno.
- La base PostgreSQL de la VM sirve **a la vez para desarrollo y producción** (laboratorio controlado). Corre `migrate` solo con migraciones revisadas y avisando al equipo, y nunca borres datos sin confirmación. Sin `DATABASE_URL` en `.env`, `settings.dev` usa SQLite local.
- Desde la PC, PostgreSQL (con SSL) y Redis (con contraseña) de la VM se usan directo, con los datos de `.env`.
- No borres archivos sin confirmación del usuario.
- Logout solo por POST con CSRF.

## Definición de hecho
```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\ruff.exe check .
.\venv\Scripts\lint-imports.exe
.\venv\Scripts\python.exe -m pytest src/diagramador -q
```
- Todo en verde.
- Agrega una entrada en `docs/bitacora.md`; si tomaste una decisión de arquitectura, escribe un ADR en `docs/decisiones/`.
- Commits pequeños por caso de uso: `feat(diagramas): gestionar_diagramas — crear y listar`.
