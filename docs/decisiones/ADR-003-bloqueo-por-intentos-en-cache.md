# ADR-003 · Bloqueo por intentos en caché

- Estado: aceptada
- Fecha: 2026-10-12
- Autor (agente): A4 Sesión (T4.1)

## Contexto

CU02 flujo 3b: cinco fallos con el mismo correo bloquean el acceso 15 minutos.
El plan prohíbe columnas nuevas en la tabla de usuarios y exige que el contador
funcione con varios procesos de Daphne en producción.

## Decisión

`RegistroIntentos` (`autenticacion/infrastructure/intentos_acceso.py`) cuenta
fallos en la caché de Django: LocMem en dev, Redis en prod (CACHES de T2.2).
La clave es `autenticacion:intentos:` + sha256 del correo normalizado; el valor
expira con `MINUTOS_BLOQUEO * 60`. La política (5 intentos, 15 minutos) vive en
`domain/reglas_acceso.py` como `debe_bloquearse`. El servicio limpia el contador
tras un login correcto.

## Alternativas consideradas

- Columna `intentos_fallidos` en Usuario: migración extra y datos sensibles en la tabla.
- Tabla nueva de intentos: más complejidad y limpieza periódica.
- Bloqueo permanente por IP: castiga a varios usuarios detrás del mismo NAT.

## Consecuencias

- Cuenta por correo aunque el usuario no exista: no revela qué correos están registrados.
- LocMem no comparte entre procesos; solo afecta a dev.
- Requiere `redis` en dependencies de producción (ya agregado en T2.2).
