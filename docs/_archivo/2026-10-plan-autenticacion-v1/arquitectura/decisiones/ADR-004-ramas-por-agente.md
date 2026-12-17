# ADR-004 · Ramas por agente

- Estado: aceptada
- Fecha: 2026-10-12
- Autor (agente): A0 Arquitecto (T0.1)

## Contexto

PAQ-01 se ejecuta con varios agentes en paralelo (A0–A6). El proyecto no tenía
repositorio git: no había ramas, historial ni forma segura de unir cambios.

## Decisión

Un repositorio git en `Proyecto/` con `main` como rama estable y una rama por agente:

| Agente | Rama |
|---|---|
| A0 Arquitecto | `chore/a0-estructura` |
| A1 Dominio | `feat/a1-dominio` |
| A2 Persistencia | `feat/a2-usuario` |
| A3 Registro | `feat/a3-registro` |
| A4 Sesión | `feat/a4-sesion` |
| A5 Interfaz | `feat/a5-interfaz` |
| A6 QA | trabaja en `main` |

Cada ola empieza cuando la anterior se une a `main`. A6 fusiona en orden A1, A2, A5, A3, A4.
Commits con prefijo del agente (`[A3] registro: vista y ruta`). `.env`, `db.sqlite3`,
`venv/` y `staticfiles/` quedan fuera de git.

## Alternativas consideradas

- Trabajar todos en `main`: conflictos sin historial previo.
- Un commit gigante al final: imposible de revisar o revertir por tarea.

## Consecuencias

- Cada tarea es un commit o rama revISIBLE de forma aislada.
- Requiere disciplina de merge; A6 verifica todo unido en la Ola 3.
