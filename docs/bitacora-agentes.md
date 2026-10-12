# Bitácora de agentes

Solo agregar entradas al final. Formato:

```
## AAAA-MM-DD · A# Nombre · T#.#
- Archivos:
- Qué se hizo:
- Pruebas: comando y resultado
- Decisiones o dudas:
- Siguiente paso:
```

## 2026-10-12 · Plan · creación
- Archivos: AGENTS.md, CLAUDE.md, docs/autenticacion/PLAN.md, plantillas de docs.
- Qué se hizo: plan de CU01 y CU02 dividido en 7 agentes y 4 olas.
- Siguiente paso: A0 ejecuta T0.1 (git) y T0.2 (alinear estructura con la 13.2).

## 2026-10-12 · A0 Arquitecto · T0.1
- Archivos: Proyecto/.git, .gitignore (ya existente, verificado).
- Qué se hizo: git init con rama main; commit inicial 'chore: esqueleto del monolito modular' (4815aa8); una rama por agente según ADR-004.
- Pruebas: git check-ignore .env → .env; git status no muestra .env, db.sqlite3 ni venv/.
- Decisiones o dudas: ninguna.
- Siguiente paso: T0.2 alinear autenticacion/ con la 13.2.

## 2026-10-12 · A0 Arquitecto · T0.2
- Archivos: autenticacion/ (ver ADR-001); docs/arquitectura/estructura.md; ADR-001.
- Qué se hizo: git mv de los casos de uso a features/*/services.py; errors.py → errores.py; infrastructure/persistence/models → infrastructure/models (+managers.py); identity/google.py → identidad_google.py; git rm de application/, infrastructure/persistence/ e infrastructure/identity/ (confirmado por el usuario); stubs de reglas_acceso, intentos_acceso, admin, plantillas, CSS y test_*.py.
- Pruebas: manage.py check → 0 issues; ruff check . → All checks passed (commit 6c61af1).
- Decisiones o dudas: cuenta_externa.py se conservó como marcador movido a infrastructure/models/; queda sin reexportar.
- Siguiente paso: T0.3 conftest.

## 2026-10-12 · A0 Arquitecto · T0.3
- Archivos: autenticacion/tests/conftest.py.
- Qué se hizo: fixtures password_valida, crear_usuario (usa get_user_model dentro de la fixture y pide db), cliente_csrf y autouse limpiar_cache.
- Pruebas: pytest --collect-only -q sobre autenticacion → sin errores (commit fbdd1d4).
- Decisiones o dudas: crear_usuario depende de la fixture db de pytest-django para que todo test que la use tenga base.
- Siguiente paso: T0.4 cerrar docs de la Ola 0.

## 2026-10-12 · A0 Arquitecto · T0.4
- Archivos: ADR-001, ADR-004, estructura.md (sección Autenticación), bitacora-agentes.md.
- Qué se hizo: revisión de AGENTS.md y PLAN.md (consistentes con T0.2); se documentan ramas y estructura 13.2.
- Pruebas: no aplica (documentación).
- Decisiones o dudas: ninguna.
- Siguiente paso: Ola 1 — A1 dominio, A2 persistencia e A5 interfaz en paralelo.

## 2026-10-12 · A1 Dominio · T1.1
- Archivos: domain/errores.py, domain/reglas_registro.py, domain/reglas_acceso.py, tests/test_reglas_registro.py, docs/autenticacion/README.md.
- Qué se hizo: cinco clases de error (ErrorAutenticacion, DatosRegistroInvalidos, CorreoYaRegistrado, CredencialesInvalidas, AccesoBloqueado); normalizar/validar nombre y correo; debe_bloquearse con MAX_INTENTOS_FALLIDOS=5 y MINUTOS_BLOQUEO=15; textos de contrato exactos en los mensajes.
- Pruebas: pytest test_reglas_registro.py → 10 passed; lint-imports → Contracts: 2 kept, 0 broken.
- Decisiones o dudas: validar_nombre lanza DatosRegistroInvalidos con mensaje de longitud; el nombre del error de confirmación usa el texto exacto del contrato.
- Siguiente paso: A2 consume normalizar_correo/normalizar_nombre en el manager (T2.1).
