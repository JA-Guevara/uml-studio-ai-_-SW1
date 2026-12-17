# ADR-006 · Comunicación entre apps: `api.py` y señales públicas

- Estado: aceptada
- Fecha: 2026-12-16

## Contexto
Varias apps necesitan datos de otras: la IA aplica cambios al diagrama, la colaboración difunde los cambios y la bitácora registra todo. Si se importan modelos y servicios internos ajenos, el monolito se acopla.

## Decisión
- Una app solo importa `otra_app.api`: funciones públicas con contratos del dominio.
- Para avisar que algo pasó, la app emisora declara señales públicas en su `api.py`. Quien escucha se conecta desde su propia infraestructura (por ejemplo, `bitacora/infrastructure/receptores.py`).
- import-linter prohíbe cualquier otro import entre apps.

## Consecuencias
- Se puede cambiar el interior de una app sin romper las demás.
- La bitácora no es dependencia de nadie.
- `api.py` documenta explícitamente lo que cada app ofrece.
