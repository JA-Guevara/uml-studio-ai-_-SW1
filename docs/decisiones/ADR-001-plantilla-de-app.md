# ADR-001 · Plantilla única de app: vertical slicing + capas limpias

- Estado: aceptada (reemplaza la ADR-001 archivada «Casos de uso en features/»)
- Fecha: 2026-12-16

## Contexto
El esqueleto anterior mezclaba dos esquemas: `application/use_cases` en unas apps y `features/<caso>/services.py` en autenticación. En `parcialsw`, la organización por tipo técnico dejó cada caso de uso repartido en cinco carpetas y produjo servicios de más de 1 000 líneas.

## Decisión
Todas las apps siguen la misma plantilla:
- `domain/` (reglas, errores, contratos, puertos), en Python puro.
- `features/<caso>/` (urls, views, forms, consumers y `services.py`, que es el caso de uso).
- `infrastructure/` (modelos ORM y adaptadores).
- `api.py` como única puerta hacia otras apps.
- `contenedor.py` solo donde hay servicios externos.

`services.py` puede usar el ORM de su propia app sin repositorios genéricos; lo externo entra por puertos.

## Alternativas consideradas
- Capas horizontales (`application/`, `presentation/`): un caso de uso disperso en varias carpetas.
- Repositorio por entidad en todas las apps: sobredimensiona un monolito pequeño sin aportar control real.

## Consecuencias
- Para tocar un caso de uso basta con abrir una sola carpeta; la trazabilidad CU ↔ feature es directa.
- import-linter vigila las 5 reglas de `02-arquitectura.md`.
- Se eliminan `application/` y `persistence/` del esqueleto (Fase 0).
