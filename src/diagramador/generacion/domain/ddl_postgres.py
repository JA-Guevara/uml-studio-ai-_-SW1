"""Generador DDL PostgreSQL 18 y auditoría de normalización (1FN–3FN). Python puro."""
from __future__ import annotations

from diagramador.generacion.domain.contratos import EntidadPlan, PlanGeneracion
from diagramador.generacion.domain.reglas_backend import CAMPOS_MONETARIOS

_MAPA_TIPO_PG = {
    "UUID": "UUID",
    "String": "VARCHAR(255)",
    "Integer": "INTEGER",
    "Long": "BIGINT",
    "Double": "DOUBLE PRECISION",
    "BigDecimal": "NUMERIC(14, 2)",
    "Boolean": "BOOLEAN",
    "LocalDate": "DATE",
    "LocalDateTime": "TIMESTAMP WITH TIME ZONE",
}


def _tipo_pg_pk(tipo_java: str) -> str:
    if tipo_java == "UUID":
        return "UUID PRIMARY KEY DEFAULT gen_random_uuid()"
    if tipo_java == "Integer":
        return "SERIAL PRIMARY KEY"
    if tipo_java == "Long":
        return "BIGSERIAL PRIMARY KEY"
    return "VARCHAR(100) PRIMARY KEY"


def _tipo_pg_fk(tipo_java: str) -> str:
    return _MAPA_TIPO_PG.get(tipo_java, "VARCHAR(100)")


def _ordenar_entidades_para_ddl(entidades: tuple[EntidadPlan, ...]) -> list[EntidadPlan]:
    """Ordena tablas para que superclases y destinos FK se creen antes que dependientes."""
    por_nombre = {e.nombre: e for e in entidades}
    pendientes = list(entidades)
    creadas: set[str] = set()
    ordenadas: list[EntidadPlan] = []
    for _ in range(len(entidades) + 1):
        progreso = False
        siguientes: list[EntidadPlan] = []
        for ent in pendientes:
            deps: set[str] = set()
            if ent.superclase and ent.superclase in por_nombre and ent.superclase != ent.nombre:
                deps.add(ent.superclase)
            for rel in ent.relaciones:
                if rel.cardinalidad in {"ManyToOne", "OneToOne"} and rel.clase_destino in por_nombre:
                    if rel.clase_destino != ent.nombre:
                        deps.add(rel.clase_destino)
            if deps <= creadas:
                ordenadas.append(ent)
                creadas.add(ent.nombre)
                progreso = True
            else:
                siguientes.append(ent)
        pendientes = siguientes
        if not progreso:
            ordenadas.extend(pendientes)
            break
    return ordenadas


def generar_ddl_postgresql(plan: PlanGeneracion) -> str:
    """Genera un script DDL PostgreSQL 18 ejecutable desde el PlanGeneracion UML 2.5."""
    por_nombre = {e.nombre: e for e in plan.entidades}
    lineas: list[str] = [
        "-- =============================================================================",
        "-- Esquema físico PostgreSQL generado automáticamente desde UML 2.5",
        f"-- Proyecto: {plan.titulo}  |  Plan #{plan.canonical_hash}",
        "-- Incluye: ENUMs, herencia JOINED, claves foráneas, CHECKs e índices.",
        "-- =============================================================================",
        "",
        'CREATE EXTENSION IF NOT EXISTS "pgcrypto";',
        "",
    ]

    if plan.enumeraciones:
        lineas.append("-- 1. Tipos enumerados")
        for en in plan.enumeraciones:
            vals = ", ".join(f"'{v}'" for v in en.valores)
            lineas.append(f"CREATE TYPE {en.nombre.lower()}_enum AS ENUM ({vals});")
        lineas.append("")

    ordenadas = _ordenar_entidades_para_ddl(plan.entidades)
    lineas.append("-- 2. Tablas de entidades")
    tablas_nm: list[tuple[str, EntidadPlan, EntidadPlan, str, str]] = []
    indices: list[str] = []

    for ent in ordenadas:
        cols: list[str] = []
        constraints: list[str] = []
        cols_usadas: set[str] = set()

        if ent.superclase and ent.superclase in por_nombre:
            padre = por_nombre[ent.superclase]
            pk_sql = f"{ent.nombre_pk_snake} {_tipo_pg_fk(ent.tipo_pk_java)} PRIMARY KEY"
            cols.append(f"    {pk_sql}")
            cols_usadas.add(ent.nombre_pk_snake)
            constraints.append(
                f"    CONSTRAINT fk_{ent.nombre_snake}_super_{padre.nombre_snake} "
                f"FOREIGN KEY ({ent.nombre_pk_snake}) REFERENCES {padre.nombre_snake} ({padre.nombre_pk_snake}) ON DELETE CASCADE"
            )
        else:
            cols.append(f"    {ent.nombre_pk_snake} {_tipo_pg_pk(ent.tipo_pk_java)}")
            cols_usadas.add(ent.nombre_pk_snake)

        for atr in ent.campos_propios_no_pk:
            if atr.nombre_snake in cols_usadas:
                continue
            cols_usadas.add(atr.nombre_snake)
            tipo_sql = f"{atr.tipo_java.lower()}_enum" if atr.es_enum else _MAPA_TIPO_PG.get(atr.tipo_java, "VARCHAR(255)")
            nulo_sql = "" if atr.es_nulo else " NOT NULL"
            check_sql = ""
            low = atr.nombre_camel.lower()
            if atr.tipo_java in {"Integer", "Long", "Double", "BigDecimal"} and any(
                k in low for k in (*CAMPOS_MONETARIOS, "cantidad", "stock", "edad")
            ):
                check_sql = f" CHECK ({atr.nombre_snake} >= 0)"
            cols.append(f"    {atr.nombre_snake} {tipo_sql}{nulo_sql}{check_sql}")

        for rel in ent.relaciones:
            if rel.cardinalidad in {"ManyToOne", "OneToOne"} and rel.clase_destino in por_nombre:
                dest = por_nombre[rel.clase_destino]
                fk_col = rel.columna_fk or f"{rel.campo_snake}_id"
                if fk_col in cols_usadas:
                    continue
                cols_usadas.add(fk_col)
                uniq = " UNIQUE" if rel.cardinalidad == "OneToOne" else ""
                cols.append(f"    {fk_col} {_tipo_pg_fk(rel.tipo_pk_destino)}{uniq}")
                on_delete = "ON DELETE CASCADE" if rel.es_composicion else "ON DELETE SET NULL"
                constraints.append(
                    f"    CONSTRAINT fk_{ent.nombre_snake}_{fk_col} "
                    f"FOREIGN KEY ({fk_col}) REFERENCES {dest.nombre_snake} ({dest.nombre_pk_snake}) {on_delete}"
                )
                indices.append(
                    f"CREATE INDEX IF NOT EXISTS idx_{ent.nombre_snake}_{fk_col} ON {ent.nombre_snake} ({fk_col});"
                )
            elif rel.cardinalidad == "ManyToMany" and rel.clase_destino in por_nombre:
                dest = por_nombre[rel.clase_destino]
                tabla_u = rel.tabla_union or f"{ent.nombre_snake}_{dest.nombre_snake}"
                tablas_nm.append((tabla_u, ent, dest, f"{ent.nombre_snake}_id", f"{rel.campo_snake}_id"))

        if ent.tiene_pk_propia:
            cols.append("    sync_id VARCHAR(64) NOT NULL UNIQUE DEFAULT gen_random_uuid()::text")
            cols.append("    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()")
            cols.append("    deleted BOOLEAN NOT NULL DEFAULT FALSE")

        cuerpo = ",\n".join(cols + constraints)
        comentario = " -- (herencia JOINED)" if ent.superclase else (" -- (superclase abstracta)" if ent.es_abstracta else "")
        lineas.append(f"CREATE TABLE IF NOT EXISTS {ent.nombre_snake} ({comentario}")
        lineas.append(cuerpo)
        lineas.append(");")
        lineas.append("")

    if tablas_nm:
        lineas.append("-- 3. Tablas intermedias (relaciones N:M)")
        vistas_nm: set[str] = set()
        for tabla_u, orig, dest, col_o, col_d in tablas_nm:
            if tabla_u in vistas_nm:
                continue
            vistas_nm.add(tabla_u)
            lineas.extend([
                f"CREATE TABLE IF NOT EXISTS {tabla_u} (",
                f"    {col_o} {_tipo_pg_fk(orig.tipo_pk_java)} NOT NULL REFERENCES {orig.nombre_snake} ({orig.nombre_pk_snake}) ON DELETE CASCADE,",
                f"    {col_d} {_tipo_pg_fk(dest.tipo_pk_java)} NOT NULL REFERENCES {dest.nombre_snake} ({dest.nombre_pk_snake}) ON DELETE CASCADE,",
                f"    PRIMARY KEY ({col_o}, {col_d})",
                ");",
                "",
            ])

    if indices:
        lineas.append("-- 4. Índices de claves foráneas")
        lineas.extend(indices)
        lineas.append("")

    return "\n".join(lineas)


def auditar_normalizacion_sql(plan: PlanGeneracion) -> dict:
    """Evalúa criterios de 1FN, 2FN y 3FN sobre el modelo físico derivado."""
    observaciones: list[dict] = []
    puntuacion = 100

    for ent in plan.entidades:
        # 1FN: detectar atributos multivaluados o listas serializadas en columnas escalares
        for atr in ent.campos_propios_no_pk:
            tipo_low = atr.tipo_uml.strip().lower()
            nom_low = atr.nombre_camel.lower()
            if tipo_low.startswith(("list<", "set<", "map<")) or nom_low.endswith(("lista", "arreglo", "array")):
                puntuacion -= 10
                observaciones.append({
                    "forma": "1FN",
                    "severidad": "advertencia",
                    "entidad": ent.nombre,
                    "mensaje": f"El atributo «{atr.nombre}» ({atr.tipo_uml}) sugiere datos multivaluados en una sola columna.",
                    "recomendacion": "Modélalo como una relación 1..* hacia una entidad hija o tabla intermedia.",
                })
            if atr.tipo_uml.strip().lower() in {"float", "double"} and any(k in nom_low for k in CAMPOS_MONETARIOS):
                puntuacion -= 5
                observaciones.append({
                    "forma": "Precisión SQL",
                    "severidad": "info",
                    "entidad": ent.nombre,
                    "mensaje": f"«{ent.nombre}.{atr.nombre}» fue promovido automáticamente a NUMERIC(14,2) / BigDecimal.",
                    "recomendacion": "Usa BigDecimal en UML para importes monetarios y evitar errores de redondeo binario.",
                })

        # 2FN/3FN: detectar claves foráneas manuales duplicadas o clases con demasiados atributos
        nombres_rel_fk = {r.columna_fk for r in ent.relaciones if r.columna_fk}
        for atr in ent.campos_propios_no_pk:
            if atr.nombre_snake.endswith("_id") and atr.nombre_snake in nombres_rel_fk:
                puntuacion -= 8
                observaciones.append({
                    "forma": "3FN",
                    "severidad": "advertencia",
                    "entidad": ent.nombre,
                    "mensaje": f"«{atr.nombre}» duplica la clave foránea ya generada por la relación UML.",
                    "recomendacion": "Elimina el atributo FK manual y deja que la relación UML gestione la clave foránea.",
                })

        if len(ent.campos_propios_no_pk) > 12:
            puntuacion -= 6
            observaciones.append({
                "forma": "3FN",
                "severidad": "advertencia",
                "entidad": ent.nombre,
                "mensaje": f"La tabla «{ent.nombre_snake}» concentra {len(ent.campos_propios_no_pk)} columnas propias.",
                "recomendacion": "Revisa si existen dependencias transitivas que convenga separar en una tabla satélite.",
            })

    if not plan.entidades:
        puntuacion = 0

    total_tablas = len(plan.entidades)
    total_fks = sum(1 for e in plan.entidades for r in e.relaciones if r.cardinalidad in {"ManyToOne", "OneToOne"})
    total_nm = sum(1 for e in plan.entidades for r in e.relaciones if r.cardinalidad == "ManyToMany")
    puntuacion = max(0, min(100, puntuacion))
    nivel = "3FN Óptima" if puntuacion >= 90 else ("2FN / Revisable" if puntuacion >= 70 else "Requiere normalizar")

    return {
        "puntaje": puntuacion,
        "nivel": nivel,
        "total_tablas": total_tablas,
        "total_enums": len(plan.enumeraciones),
        "total_fks": total_fks,
        "total_tablas_nm": total_nm,
        "observaciones": observaciones,
    }
