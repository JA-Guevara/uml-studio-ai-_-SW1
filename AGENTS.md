# AGENTS.md — reglas para trabajar en el proyecto (personas, Claude, Codex u otro agente)

Diagramador UML colaborativo · monolito modular en Django 6 · IA local como único servicio externo.
**Documento principal:** [`docs/DOCUMENTACION.md`](docs/DOCUMENTACION.md). Léelo antes de programar.

## Dónde va cada cosa
| Qué | Dónde |
|---|---|
| Regla del negocio | `<app>/domain/` (Python puro) |
| Caso de uso | `<app>/features/<caso>/services.py` |
| Ruta, vista, formulario, consumer | `<app>/features/<caso>/` |
| Tabla (ORM) | `<app>/infrastructure/models/` (y se reexporta en `<app>/models.py`) |
| Servicio externo (IA) | `asistente_ia/infrastructure/`, elegido **solo** en `asistente_ia/contenedor.py` |
| Lo que otra app puede usar | `<app>/api.py` |
| Lo que `diagramas` necesita de arriba | Un puerto en `diagramas/domain/puertos.py`, registrado con `diagramas.api.registrar_*()` |
| Plantillas · estáticos | `<app>/templates/<app>/` · `<app>/static/<app>/` |
| Utilidad técnica compartida | `config/utils/` (sin negocio) |

## Reglas (las vigila import-linter)
1. La vista solo llama a su `services.py`.
2. `services.py` usa el ORM de su propia app; lo externo entra por un puerto.
3. La IA externa solo se importa en `asistente_ia/contenedor.py`.
4. Una app solo importa `otra_app.api`.
5. `domain/` no importa Django.
6. Las dependencias entre apps van solo hacia abajo:
   `inicio` → `asistente_ia` · `intercambio_xmi` · `generacion` → `bitacora` → `colaboracion` → `diagramas` → `autenticacion`.

## Interfaz
- HTMX y Alpine se sirven desde `inicio/static/vendor/`, nunca desde un CDN.
- Colores solo con los tokens `--color-*` de `global.css`.
- Toasts para avisos, confirmación antes de acciones destructivas y estado de carga en cada acción.
- Los formularios funcionan sin JavaScript.

## Seguridad
- Nunca escribas credenciales, claves ni `DATABASE_URL` en código, pruebas, documentación ni commits. Todo va en `.env` (fuera de git).
- Las pruebas usan **solo** `settings.test` (SQLite en memoria). Nunca corras pruebas contra la base de la VM.
- La base PostgreSQL de la VM sirve para desarrollo y producción (laboratorio). Corre `migrate` solo con migraciones revisadas y avisando al equipo.
- No borres datos ni archivos sin confirmación del usuario.

## Definición de hecho
```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\ruff.exe check src tests
.\venv\Scripts\lint-imports.exe
.\venv\Scripts\python.exe -m pytest -q
node --test src\diagramador\diagramas\tests\*.test.cjs
```
- Todo en verde (o `.\deploy\verificar_entrega.ps1`).
- Una entrada en `docs/bitacora.md`. Si tomaste una decisión de arquitectura, un ADR en `docs/decisiones/`.
- Commits pequeños por caso de uso: `feat(diagramas): versionar_diagrama — comparar`.
