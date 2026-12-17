# 01 · Visión y alcance

## Qué es
Herramienta CASE web para **diseñar diagramas de clases UML 2.5 en equipo**, asistida por **IA local** (integrante del equipo, voz local, visión y modo tutor), que a partir del modelo y las reglas de negocio de sus métodos **genera coordinadamente un backend Spring Boot + PostgreSQL** y una **app móvil Flutter** (con editor visual de estilos previo, voz offline Vosk y almacenamiento local con sincronización).

Se construye como **un solo monolito modular Django**. La única pieza externa es el servidor de IA local (ver [04-ia-local](04-ia-local.md)).

## Criterio de alcance (acordado 16-12-2026)
El foco está 100 % en el **proceso del diagramador de punta a punta** (1.er + 2.º parcial integrados).
- **Acceso mínimo (ya hecho):** registro, inicio y cierre de sesión por correo con bloqueo por intentos. **Se descartan** Google OAuth, MFA y perfil ampliado.
- **Colaboración reforzada:** roles (`Propietario`, `Editor`, `Lector`), invitaciones, bloqueo por elemento en servidor, presencia/cursores, notificaciones in-app + Web Push (VAPID) y **compartir por enlace (solo lectura y colaborativo) con vencimiento y QR**.
- **Datos para la rúbrica sin MongoDB:** PostgreSQL (relacional + JSONB documental + `pgvector` vectorial) + Redis (Streams para registro de cambios NoSQL + bloqueos + Channels).

## Requisitos funcionales consolidados (1.er y 2.º parcial)
| Código | Requisito | App |
|---|---|---|
| RF01 | Registro, inicio y cierre de sesión seguro por correo (mínimo necesario) | `autenticacion` |
| RF02 | Crear, listar, buscar, renombrar, duplicar y eliminar diagramas; plantillas | `diagramas` |
| RF03 | Lienzo UML 2.5 completo: clases, interfaces, abstractas, enums, notas; atributos/métodos (`+ - # ~`, parámetros, `static`); 7 relaciones, multiplicidades, roles y clase asociación | `diagramas` |
| RF04 | Especificación funcional de métodos con reglas de negocio (pre/postcondiciones, validaciones, exposición `internal \| api \| user_action`) | `diagramas` |
| RF05 | Validador QA del modelo UML con explicaciones didácticas (PK, duplicados, ciclos de herencia, métodos) | `diagramas` |
| RF06 | Borrador automático, versiones restaurables con respaldo previo y comparador visual de diferencias | `diagramas` |
| RF07 | Deshacer/rehacer, atajos y exportar diagrama como PNG, SVG o PDF | `diagramas` |
| RF08 | Invitar colaboradores por correo con rol (`Propietario`, `Editor`, `Lector`), aceptar/rechazar, cambiar rol y retirar | `colaboracion` |
| RF09 | Tiempo real: presencia (con IA visible), cursores, bloqueo por elemento en servidor (`423` + TTL), `/ping` latencia y resincronización | `colaboracion` |
| RF10 | Notificaciones in-app en tiempo real + Web Push (VAPID) para invitaciones y versiones | `colaboracion` |
| RF11 | Compartir por enlace (solo lectura público e invitación colaborativa) con rol, vencimiento, revocación y QR | `colaboracion` |
| RF12 | Exportar e importar XMI compatible con Enterprise Architect sin pérdida + vista previa XMI/JSON | `intercambio_xmi` |
| RF13 | IA como integrante del equipo: chat grupal con contexto/autoría, actividad por miembro, acciones tipadas con confirmación, posicionamiento `near` e IA proactiva | `asistente_ia` |
| RF14 | Voz local en el diagramador (Whisper) + intérprete determinista de comandos simples antes del LLM | `asistente_ia` |
| RF15 | Imagen → diagrama UML (detección + visión Ollama con respaldo Gemini) | `asistente_ia` |
| RF16 | IA local (Ollama) + RAG (`pgvector`/fallback) + respaldo Gemini con rotación automática ante 429 + motor de reglas | `asistente_ia` |
| RF17 | Asistente tutor paso a paso: tour guiado inicial y explicaciones contextuales UML | `asistente_ia` / `inicio` |
| RF18 | Editor visual de estilos Flutter (`ThemeV2`) con validación WCAG, presets y previsualización fiel (`ui_manifest`) previa a exportar | `generacion` |
| RF19 | Generación coordinada (`PlanGeneracion` + preflight + vista previa de código) de Spring Boot completo: JPA completo (`@OneToMany`/`@ManyToOne`/`@OneToOne`/`@ManyToMany`, cascada/`orphanRemoval`, `@Inheritance`, `enum`), reglas de métodos, auto-JWT opcional, `/sync`, `data.sql`, Postman, `requests.http`, Docker y `mvnw` | `generacion` |
| RF20 | App Flutter generada coordinada con el backend: estilos fieles, formularios, acciones de negocio y comandos de voz offline (Vosk) | `generacion` |
| RF21 | Modo sin conexión en la App Flutter generada: almacenamiento local SQLite/Drift, cola de operaciones pendientes y sincronización contra `/sync` | `generacion` |
| RF22 | Bitácora de actividad NoSQL en Redis Streams (con respaldo automático en PostgreSQL), filtros y vista en vivo | `bitacora` |
| RF23 | Ficha de entrega con QR (documentación, repositorio, demo, APK) y vista móvil responsive de consulta | `inicio` |

## Actores
Visitante · Diagramador · Colaborador (`Propietario`/`Editor`/`Lector`) · IA local (Ollama/Whisper) · Enterprise Architect.
