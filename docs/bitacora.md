# Bitácora

Una entrada por sesión de trabajo: fecha · qué se hizo · verificación · siguiente paso.
El historial de la migración (16 y 17 de diciembre) está en `_archivo/2026-12-migracion/bitacora.md`.

## 2026-12-17 · Orden de la estructura y documentación nueva
- **Respaldo:** commit `1d6a7d8` con el estado previo.
- **Ciclos entre apps eliminados:** `diagramas` ya no importa `colaboracion`, `asistente_ia` ni `intercambio_xmi`.
  - Los recibe por puertos (`diagramas/domain/puertos.py`) registrados en `AppConfig.ready()` y guardados en `diagramas/contenedor.py`.
  - Nuevo contrato `layers` en import-linter (13 contratos). Ver ADR-017.
- **Autenticación en la plantilla:**
  - `domain/reglas.py` une las reglas de registro y de acceso.
  - `DatosRegistro` pasa a `domain/contratos.py`.
  - Se borraron los marcadores de Google (`identidad_google.py`, `cuenta_externa.py`).
- **`api.py` delgados:**
  - `colaboracion.enviar_invitaciones_iniciales` y `crear_enlace_inicial` delegan en sus casos de uso; se quitó la lógica duplicada.
  - Las lecturas de `bitacora` pasan a `infrastructure/consultas.py`.
- **Asistente IA en su app:** el panel (`asistente_ia/templates/asistente_ia/panel_asistente.html`) y su estado JS (`asistente_ia/static/asistente_ia/js/asistente_editor.js`) salieron de `diagramas`. El editor bajó de 2 404 a 1 836 líneas.
- **Orden menor:**
  - QR único en `config/utils/qr.py` (estaba duplicado y `inicio` importaba `segno` directo).
  - Modelos de `colaboracion` en un archivo por modelo.
  - Prueba de canales de `config/` movida a `tests/`.
  - Se quitó el `urls.py` vacío de `editar_tiempo_real`.
- **Limpieza:** cachés y `staticfiles/` generados borrados; `.env.example` con las variables de IA local. La IA local sigue en la carpeta hermana `..\ia-local` (no dentro del repositorio).
- **Documentación:**
  - `docs/01`–`09`, `docs/AGENTS.md` y la bitácora anterior pasan a `_archivo/2026-12-migracion/`.
  - Nuevo documento único: `DOCUMENTACION.md`.
- **Verificación** (Python 3.12, Django 6.1.4):
  - `check`, `makemigrations --check`, `ruff` y `lint-imports` (13/13) en verde.
  - `pytest`: 149 aprobadas.
  - Node: 38/38.
  - Backend generado: compila con Maven y pasa CRUD y `/api/sync`.
  - Recorrido funcional: 68/68.
  - Navegador real: el lienzo y el asistente funcionan sin errores de JavaScript.
- **Siguiente paso:**
  - Subir el repositorio a GitHub privado.
  - Pruebas reales: Flutter en un celular, proveedores de IA y Enterprise Architect.
