# ADR-017 · Capas entre apps y puertos registrados (sin ciclos)

- Estado: aceptada (completa ADR-006)
- Fecha: 2026-12-17

## Contexto
La auditoría del 17-12-2026 encontró tres ciclos de dependencias:
- `diagramas` ↔ `colaboracion`: el lienzo pedía permisos y bloqueos, y la colaboración pedía los diagramas.
- `diagramas` → `asistente_ia` → `diagramas`: crear desde foto.
- `diagramas` → `intercambio_xmi` → `diagramas`: crear desde XMI.

El núcleo dependía de las apps superiores. import-linter no lo detectaba porque solo prohibía los imports internos, no la dirección de la dependencia.

## Decisión
1. **Orden de capas fijo**, de arriba hacia abajo; una app solo depende de las de abajo:
   `inicio` → `asistente_ia` · `intercambio_xmi` · `generacion` (independientes entre sí) → `bitacora` → `colaboracion` → `diagramas` → `autenticacion`.
2. **Inversión de dependencias en `diagramas`.** `diagramas/domain/puertos.py` define los puertos `ControlAcceso`, `AsistenteModelos` e `ImportadorXMI`. Cada app superior registra su implementación en `AppConfig.ready()` con `diagramas.api.registrar_*()`, y los casos de uso las obtienen de `diagramas/contenedor.py`. Las implementaciones registradas son los módulos `api.py` de `colaboracion`, `asistente_ia` e `intercambio_xmi`.
3. **`api.py` delgado.** Cuando una función pública coincide con un caso de uso, delega en su `services.py` en lugar de repetir la lógica; las lecturas van a `infrastructure/`. Ejemplos: `colaboracion.enviar_invitaciones_iniciales` y `bitacora.actividad_*`.
4. **La bitácora se puede leer desde arriba** (el asistente responde «¿qué hizo cada uno?»), pero **escribe solo escuchando señales**. Ninguna app de abajo la importa.
5. **`inicio` es la portada** y la capa más alta: compone las API de las demás apps (panel y ficha QR) y no tiene modelos. Las utilidades técnicas compartidas, como el QR, van en `config/utils/`.
6. **import-linter** agrega un contrato `layers` con el orden del punto 1. Las pruebas (`*.tests`) quedan fuera de ese contrato.

## Consecuencias
- `diagramas` no importa a ninguna otra app, así que se puede probar y razonar de forma aislada.
- Si una app superior no registra su puerto, el error es explícito (`PuertoNoRegistrado`), no un `ImportError` circular.
- Las pruebas pueden seguir reemplazando funciones de `colaboracion.api` o `asistente_ia.api` con `patch`, porque se registra el módulo y no una copia de sus funciones.
