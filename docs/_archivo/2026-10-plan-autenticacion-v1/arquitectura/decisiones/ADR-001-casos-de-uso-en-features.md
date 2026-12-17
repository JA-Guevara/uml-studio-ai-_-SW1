# ADR-001 · Casos de uso en features/

- Estado: aceptada
- Fecha: 2026-10-12
- Autor (agente): A0 Arquitecto (T0.2)

## Contexto

El esqueleto inicial colocaba la lógica de caso de uso en `application/use_cases/<caso>.py`
con puertos en `application/ports/`, pero la documentación v3 (apartado 13.2) define
`features/<caso>/services.py`. Convivían dos estructuras y A3–A5 no sabrían dónde escribir.

## Decisión

Autenticación sigue la 13.2: cada caso de uso vive completo en
`features/<caso>/` (services.py, forms.py, views.py, urls.py). Se retiraron
`application/` (incluidos ports y use_cases) de `autenticacion/`. Los servicios
iniciales se movieron con `git mv` para conservar la historia.

## Alternativas consideradas

- Mantener `application/` y ajustar la documentación: dos fuentes de verdad y
  contratos de import-linter más complejos.
- Dejar ambos esquemas en paralelo: confusión de propiedad de archivos entre agentes.

## Consecuencias

- Un solo lugar por caso de uso; A3 y A4 editan features/ sin pisarse.
- Las demás apps aún conservan `application/`; se migran al entrar a su PAQ correspondiente.
- `cerrar_sesion` no lleva services.py: usa `AutenticacionService` de `iniciar_sesion` (13.2).
