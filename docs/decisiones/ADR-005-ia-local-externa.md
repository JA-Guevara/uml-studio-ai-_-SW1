# ADR-005 · IA local como único servicio externo, detrás de puertos

- Estado: aceptada
- Fecha: 2026-12-16

## Contexto
En `parcialsw` la IA tenía dos caminos paralelos y se importaba desde varios lugares. La voz dependía del navegador (Web Speech API) y el "texto a UML" no usaba el modelo de lenguaje.

## Decisión
- La IA corre fuera de Django: **Ollama** para el lenguaje y la visión, y **Whisper** para la voz, en la máquina local. LM Studio y Gemini quedan como alternativas.
- `asistente_ia/domain/puertos.py` define `ProveedorLenguaje`, `Transcriptor` y `LectorVision`.
- Los adaptadores viven en `asistente_ia/infrastructure/` y **solo `asistente_ia/contenedor.py` los importa**, eligiendo según `.env`.
- Hay un único flujo: reglas → modelo con JSON estructurado → política de acciones → confirmación del usuario. Si falla un modelo se rota al siguiente y, al final, al motor de reglas.
- El celular habla solo con Django, nunca directo con la IA.

## Consecuencias
- Cambiar de proveedor es editar `.env`.
- Sin IA disponible, el sistema sigue funcionando con reglas.
- Se cumplen RNF02 (no hay claves en el cliente) y RNF10 (rotación ante 429).
