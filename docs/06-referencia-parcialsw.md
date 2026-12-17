# 06 · Referencia: `parcialsw` (CASE Inteligente, 2.º parcial)

Ubicación: `D:\Uagrm\2 - 2026\Ingenieria de Software I\Parciales\parcialsw` (`main`, commit `32a8ae5`, 10-11-2026). Análisis estático del 16-12-2026. Se usa **solo como referencia de funciones**: no se copia su arquitectura.

## Composición
```
parcialsw/
├── backend/    FastAPI + SQLAlchemy + PostgreSQL + MongoDB + Redis   (~30 000 líneas, ~100 endpoints)
├── ai-engine/  la "IA local": librería que importa el backend         (~8 000 líneas)
├── frontend/   React 19 + Vite + zustand; lienzo SVG propio            (~13 000 líneas)
├── mobile/     Flutter: lectura, chat de IA, notificaciones FCM
├── infra/      Terraform AWS · docker-compose · CI GitHub
└── docs/       fases del 1.er y 2.º parcial · plan V0.1–V3.4
```

| Módulo backend | Qué hace | Equivalente nuestro |
|---|---|---|
| `acceso_usuarios` | Registro, JWT, roles globales, auditoría | `autenticacion` |
| `proyectos_colaboracion` | Proyectos, integrantes, roles y permisos, invitaciones, versiones, registro de cambios | `colaboracion` + `diagramas` (versiones) |
| `modelado_uml` | Clases, atributos, métodos, relaciones, especificación de métodos, XMI | `diagramas` + `intercambio_xmi` |
| `asistente_proyecto` | Chat IA, memoria, acciones confirmables, IA proactiva | `asistente_ia` |
| `generacion_software` | Spring Boot, Flutter, generación coordinada, temas | `generacion` |
| `notificaciones` | In-app, Web Push, FCM | `colaboracion/responder_invitaciones` |

## La IA de parcialsw
Tiene **dos caminos en paralelo**:

1. **Chat del asistente** (bien diseñado):
   - Clasifica las intenciones y sanea el texto.
   - Usa el motor de reglas o un modelo de lenguaje: Ollama con Qwen 2.5 Coder, local o en AWS, o Gemini.
   - El modelo devuelve JSON validado con **acciones propuestas** que pasan un filtro y se aplican solo después de la confirmación.
2. **Endpoints texto, voz e imagen → UML** (`motor_local.py`, 1 553 líneas):
   - **Texto**: reglas, no usa el modelo de lenguaje.
   - **Voz**: no es local. La transcribe el navegador con la Web Speech API; el servidor solo normaliza el texto.
   - **Imagen**: OpenCV + Tesseract y, como segundo paso, el modelo de visión `qwen3-vl:2b` en Ollama.
   - El "RAG" es una comparación simple de palabras y el "entrenamiento" son solo planes escritos.

## Problemas que no repetimos
| Problema | Cómo lo evitamos |
|---|---|
| Organizado por tipo técnico (`routers/`, `services/`, `models/`): un caso de uso queda en 5 carpetas | `features/<caso>/` |
| Sin dominio puro: los servicios usan el ORM y Mongo directamente | `domain/` puro y puertos para lo externo |
| Servicios gigantes (`servicio_proyectos` 1 303 líneas, `servicio_uml` 1 106, `PaginaEditorUML` 2 007) | Un servicio por caso de uso |
| Tres bases (PostgreSQL + Mongo + Redis) con outbox y conciliación; error 500 al crear una versión y el chat caído sin Mongo | Una sola base PostgreSQL con JSONB |
| Dos caminos de IA y la IA importada desde varios lugares | Un solo puerto y un solo `contenedor.py` |
| Sin bloqueo por elemento en tiempo real | Política de bloqueo en `colaboracion` |
| Sin rotación de modelos ante el error 429 | Rotación en los adaptadores (RNF10) |

## Qué rescatamos
| Pieza | Origen en parcialsw | Destino |
|---|---|---|
| Contratos de IA y 16 tipos de acción | `ai-engine/ai_engine/orchestration/contratos.py` | `asistente_ia/domain/contratos.py` |
| Clasificador de intenciones, saneador y presupuesto de contexto | `orchestration/clasificador_intenciones.py`, `context/*` | `asistente_ia/domain/reglas.py` |
| Política de acciones | `orchestration/politica_acciones.py` | `asistente_ia/domain/politica_acciones.py` |
| Orquestador (reglas → modelo → respaldo) | `orchestration/orquestador_unificado.py` | `asistente_ia/features/conversar_asistente/services.py` |
| Proveedores Ollama y Gemini | `providers/proveedor_ollama.py`, `proveedor_gemini.py` | `asistente_ia/infrastructure/proveedores/` |
| Lector de imágenes | `inference/lector_vision_uml.py`, `preprocessing/detector_imagen_uml.py` | `asistente_ia/infrastructure/vision/` |
| Prompt del sistema | `prompts/unified_system.md` | `asistente_ia/infrastructure/prompts/sistema.md` |
| Mapeo UML ↔ XMI | `backend/app/modules/modelado_uml/engine/xmi.py` | `intercambio_xmi/domain/mapeo_uml_xmi.py` |
| Validador UML | `modelado_uml/engine/validador.py` | `diagramas/domain/reglas.py` |
| Permisos por rol e invitaciones | `proyectos_colaboracion/permisos.py`, `servicio_invitaciones.py` | `colaboracion/domain/reglas.py` |
| Eventos de tiempo real | `backend/app/websocket/router.py` | `colaboracion/features/editar_tiempo_real/` |
| Generación coordinada | `generacion_software/coordinated_generator/` | `generacion/domain/plan_generacion.py` + plantillas Jinja2 |

Radiografía archivo por archivo: proyecto de Claude, doc `estructura-parcialsw.md`.
