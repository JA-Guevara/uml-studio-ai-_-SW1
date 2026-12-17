"""Reglas puras de mapeo UML 2.5 → Dart / Flutter / SQLite offline / Vosk voz offline."""
from __future__ import annotations

MAPA_DART = {
    "String": ("String", "TEXT", "''"),
    "Integer": ("int", "INTEGER", "0"),
    "Long": ("int", "INTEGER", "0"),
    "Double": ("double", "REAL", "0.0"),
    "BigDecimal": ("double", "REAL", "0.0"),
    "Boolean": ("bool", "INTEGER", "false"),
    "LocalDate": ("String", "TEXT", "''"),
    "LocalDateTime": ("String", "TEXT", "''"),
    "UUID": ("String", "TEXT", "''"),
    "void": ("void", "TEXT", "''"),
}


def tipo_dart_y_sqlite(tipo_java: str, es_enum: bool) -> tuple[str, str, str]:
    """Devuelve `(tipo_dart, tipo_sqlite, valor_defecto_dart)`."""
    if es_enum:
        return "String", "TEXT", "''"
    return MAPA_DART.get(tipo_java, ("String", "TEXT", "''"))


def construir_gramatica_voz_espanol(entidades: list[dict]) -> list[dict]:
    """Genera el diccionario de intenciones de voz offline (Vosk) a partir de las entidades UML."""
    comandos: list[dict] = []
    for ent in entidades:
        nombre = ent["nombre"]
        snake = ent["nombre_snake"]
        ruta = ent["ruta_api"]
        comandos.append(
            {
                "entidad": nombre,
                "ruta_api": ruta,
                "frases_crear": [f"crear {snake}", f"nuevo {snake}", f"registrar {snake}"],
                "frases_listar": [f"listar {ent['nombre_plural']}", f"ver {ent['nombre_plural']}", f"mostrar {snake}"],
                "frases_eliminar": [f"eliminar {snake}", f"borrar {snake}"],
                "campos": [a["nombre_camel"] for a in ent["atributos"] if not a["es_clave_primaria"]],
            }
        )
    return comandos
