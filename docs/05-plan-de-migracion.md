# 05 · Plan de migración

Objetivo: pasar del proyecto actual (autenticación funcionando y demás apps en esqueleto) a la estructura de [03-estructura-del-proyecto](03-estructura-del-proyecto.md) y luego completar todos los casos de uso. Se toman como referencia de funciones las piezas de `parcialsw` ([06](06-referencia-parcialsw.md)).

## Punto de partida (16-12-2026)
| Qué | Estado |
|---|---|
| `autenticacion` | CU01 y CU02 funcionando, 36 pruebas en verde, interfaz v2. CU03 y Google son marcadores. |
| `inicio` | Carcasa, navbar, componentes, toasts, HTMX y Alpine locales. |
| `diagramas`, `colaboracion`, `asistente_ia`, `intercambio_xmi`, `generacion`, `bitacora` | Solo esqueleto: `urlpatterns = []` y carpetas `application/` vacías. |
| Repositorio | git en `main` (`8711c98`), sin remoto. Django 6.1.2 en el venv (la documentación pedía 5.2 LTS). |

## Fase 0 · Limpieza y esqueleto — ✅ hecha el 2026-12-16
1. Borrar los cachés (`.ruff_cache`, `.import_linter_cache`, `.tmp`, `.pytest_cache`) y confirmar que `db.sqlite3` y `.env` siguen fuera de git.
2. En todas las apps, quitar `application/` (`ports/`, `use_cases/`) e `infrastructure/persistence/`.
3. Crear la plantilla en cada app: `api.py`, `domain/` (reglas, errores, contratos y, si aplica, puertos), `features/<caso>/`, `infrastructure/models/`, `templates/<app>/` y `static/<app>/`.
4. Crear `ia_local/` y `asistente_ia/contenedor.py` vacíos.
5. Reescribir los contratos de import-linter en `pyproject.toml` con las 5 reglas de [02-arquitectura](02-arquitectura.md#4-las-5-reglas).
6. Pruebas: `tests/` dentro de cada app que las tenga; `tests/` en la raíz solo para las conexiones reales.

**Hecho cuando:** `manage.py check`, `ruff check .` y `lint-imports` están en verde, y la estructura coincide con 03.

## Fase 1 · Autenticación a la plantilla (CU01–CU03)
1. Unir `domain/reglas_registro.py` y `domain/reglas_acceso.py` en `domain/reglas.py` y crear `domain/contratos.py` (`DatosRegistro`, `DatosPerfil`).
2. Renombrar `iniciar_sesion_social` a `iniciar_sesion_google`.
3. Crear `autenticacion/api.py` con `obtener_usuario(id)` y `datos_publicos(usuario)`.
4. Implementar CU03 `gestionar_perfil` (nombre, contraseña) e inicio de sesión con Google (django-allauth).

**Hecho cuando:** las 36 pruebas siguen en verde, hay pruebas nuevas de CU03 y Google, y no cambió ningún texto de contrato.

## Fase 2 · Diagramas y lienzo (CU04–CU06, CU17) — ciclo I
1. `domain/modelo_uml.py` y `reglas.py`: clases, interfaces, atributos, métodos, 7 tipos de relación y multiplicidades; validaciones.
2. Modelos `diagrama` (lienzo JSONB, borrado lógico, plantilla) y `version`.
3. Features: `gestionar_diagramas` (crear, listar, buscar, renombrar, duplicar, eliminar, plantillas), `disenar_lienzo` (API JSON + borrador automático), `versionar_diagrama` y `exportar_imagen`.
4. Lienzo AntV X6 en `static/diagramas/lienzo/`.
5. `api.py`: `obtener_modelo`, `aplicar_cambios` y la señal `diagrama_modificado`.

Referencia en parcialsw: `modelado_uml/engine/validador.py`, `schemas/uml.py`, `PaginaEditorUML.tsx` (interacciones del editor).

## Fase 3 · Colaboración (CU07, CU08, CU15, CU16) — ciclo II
1. `domain/reglas.py`: roles (Propietario, Editor, Lector) con permisos, invitaciones con vencimiento y política de bloqueo por elemento.
2. Features: `gestionar_colaboradores`, `responder_invitaciones` (con notificaciones), `compartir_enlace` (rol, vencimiento, vista pública) y `editar_tiempo_real` (consumer: presencia, bloqueo, SYNC, ACK y rechazo).
3. `api.py`: `puede_editar`, `rol_de`. Escucha `diagrama_modificado` para difundir el cambio por WebSocket.

Referencia en parcialsw: `proyectos_colaboracion/permisos.py`, `servicio_invitaciones.py`, `websocket/router.py` (tipos de eventos). **Se agrega el bloqueo por elemento, que parcialsw no tiene.**

## Fase 4 · Intercambio XMI (CU11, CU12) — ciclo II
1. Portar `modelado_uml/engine/xmi.py` de parcialsw a `domain/mapeo_uml_xmi.py`, separando la lectura y escritura de XML en `infrastructure/xml_lxml.py`.
2. Probar con un XMI exportado de Enterprise Architect.

## Fase 5 · Asistente IA (CU09, CU10) — ciclo III
1. Portar los contratos (`ResultadoIA`, `AccionPlanificada`), el clasificador de intenciones, la política de acciones, el presupuesto de contexto, el saneador y el prompt `unified_system.md`.
2. Puertos y adaptadores: Ollama, LM Studio, Gemini, reglas, Whisper y visión; elección en `contenedor.py`.
3. Features: `conversar_asistente` (streaming por WebSocket), `confirmar_acciones` (→ `diagramas.api`), `editar_por_voz` (audio → Whisper) e `imagen_a_diagrama` (OpenCV + visión de Ollama).
4. Rotación de modelos ante el error 429 (RNF10).

Referencia en parcialsw: `ai-engine/orchestration/*`, `providers/proveedor_ollama.py`, `proveedor_gemini.py`, `inference/lector_vision_uml.py` y `asistente_proyecto/services/constructor_contexto.py`. **No se porta `motor_local.py`**: era un camino paralelo de reglas.

## Fase 6 · Generación (CU13, CU14) — ciclo IV
1. `domain/plan_generacion.py`: modelo intermedio desde el UML; reglas JPA (incluida la herencia con `@Inheritance`) y reglas Flutter.
2. Plantillas Jinja2: entidades, DTOs, mappers, repositorios, servicios, controladores con `/sync`, `data.sql`, `application.yml` y colección Postman; en Flutter, pantallas, servicios, drift con cola de sincronización y voz offline.
3. Prueba de referencia: generar un diagrama fijo, `mvn package` y levantarlo contra PostgreSQL.

Referencia en parcialsw: `coordinated_generator/` (plan, emisores, contrato cruzado) y `plantillas_spring_boot.py` / `plantillas_flutter.py` (pasarlas a `.j2`).

## Fase 7 · Bitácora y despliegue (CU18)
1. `bitacora/infrastructure/receptores.py` escucha las señales públicas; `consultar_bitacora` filtra por fecha, usuario y tipo.
2. Despliegue: EC2 + Nginx + Daphne (systemd) + Redis + PostgreSQL, siguiendo `deploy/`.

## Definición de hecho (todas las fases)
- `manage.py check`, `ruff check .`, `lint-imports` y las pruebas en verde.
- La estructura coincide con [03](03-estructura-del-proyecto.md) y se respetan las 5 reglas.
- Entrada nueva en [bitacora.md](bitacora.md); si hubo una decisión, un ADR nuevo en `decisiones/`.
- Commits pequeños por caso de uso: `feat(diagramas): gestionar_diagramas — crear y listar`.
- Nunca `migrate` contra la base de producción sin confirmación.
