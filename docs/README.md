# Documentación — Diagramador UML colaborativo (Django)

Ingeniería de Software I · UAGRM · 2-2026 · Mesa examinadora.
Esta carpeta define **cómo está organizado el proyecto** y **cómo se migra** a la nueva estructura. Antes de escribir código, lee los documentos en orden.

| N.º | Documento | Para qué sirve |
|---|---|---|
| 01 | [Visión y alcance](01-vision-y-alcance.md) | Qué es el sistema, requisitos, casos de uso y ciclos |
| 02 | [Arquitectura](02-arquitectura.md) | Monolito modular, capas, plantilla de app y las 5 reglas |
| 03 | [Estructura del proyecto](03-estructura-del-proyecto.md) | Árbol completo de carpetas y archivos |
| 04 | [IA local](04-ia-local.md) | Cómo funciona la IA, cómo levantarla y cómo usarla desde el celular |
| 05 | [Plan de migración](05-plan-de-migracion.md) | Fases, orden de trabajo y definición de hecho |
| 06 | [Referencia: parcialsw](06-referencia-parcialsw.md) | Qué tiene el proyecto del 2.º parcial y qué rescatamos |
| 07 | [Verificación de entrega](07-verificacion-entrega.md) | Pruebas reproducibles, estado comprobado y condiciones pendientes |
| 08 | [Seguimiento de requisitos](08-seguimiento-rf.md) | Correcciones y pruebas pendientes respecto al catálogo de las 21:00 |
| — | [Decisiones (ADR)](decisiones/) | Decisiones de arquitectura con su motivo |
| — | [Bitácora](bitacora.md) | Registro de lo que se hace en cada paso de la migración |

## Fuentes
- **Documentación oficial del análisis y diseño** (v4, RF01–RF16, RNF01–RNF11, CU01–CU18): `OneDrive\Uagrm\2-2026\Ingenieria de Software I\Documentacion\documentacion.md` y su visor de diagramas.
- **Proyecto de referencia** del 2.º parcial: `D:\Uagrm\2 - 2026\Ingenieria de Software I\Parciales\parcialsw`.
- **Documentos anteriores** (plan multiagente de autenticación v1 e interfaz v2, octubre 2026): `docs/_archivo/2026-10-plan-autenticacion-v1/`. Son solo historial; no se siguen.

## Regla de oro
Cada cosa tiene **un solo lugar**: la regla en `domain/`, el caso de uso en `features/<caso>/services.py`, lo externo en `infrastructure/` y la elección del adaptador externo en `contenedor.py`. Si dudas dónde va algo, revisa [02-arquitectura](02-arquitectura.md).
