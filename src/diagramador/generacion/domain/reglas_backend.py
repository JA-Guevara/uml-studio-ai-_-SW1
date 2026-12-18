"""Reglas puras de mapeo UML 2.5 → Java 17 / Spring Boot 3 / JPA / Jakarta Validation."""
from __future__ import annotations

import re
import unicodedata

MAPA_JAVA = {
    "string": "String",
    "texto": "String",
    "char": "String",
    "int": "Integer",
    "integer": "Integer",
    "long": "Long",
    "double": "Double",
    "float": "Double",
    "decimal": "BigDecimal",
    "bigdecimal": "BigDecimal",
    "bool": "Boolean",
    "boolean": "Boolean",
    "date": "LocalDate",
    "localdate": "LocalDate",
    "datetime": "LocalDateTime",
    "timestamp": "LocalDateTime",
    "localdatetime": "LocalDateTime",
    "uuid": "UUID",
    "void": "void",
}

CAMPOS_MONETARIOS = (
    "precio",
    "total",
    "monto",
    "subtotal",
    "costo",
    "tarifa",
    "salario",
    "sueldo",
    "descuento",
    "importe",
)

PALABRAS_RESERVADAS_JAVA = frozenset({
    "abstract", "assert", "boolean", "break", "byte", "case", "catch", "char",
    "class", "const", "continue", "default", "do", "double", "else", "enum",
    "extends", "false", "final", "finally", "float", "for", "goto", "if",
    "implements", "import", "instanceof", "int", "interface", "long", "native",
    "new", "null", "package", "private", "protected", "public", "record",
    "return", "sealed", "short", "static", "strictfp", "super", "switch",
    "synchronized", "this", "throw", "throws", "transient", "true", "try",
    "var", "void", "volatile", "while", "yield", "permits",
})


def _sin_acentos(texto: str) -> str:
    return "".join(
        ch for ch in unicodedata.normalize("NFKD", texto or "") if not unicodedata.combining(ch)
    )


def _segmento_pascal(parte: str) -> str:
    if len(parte) > 1 and parte.isupper():
        return parte.capitalize()
    return parte[0].upper() + parte[1:]


def _segmento_camel_inicial(parte: str) -> str:
    if parte.isupper():
        return parte.lower()
    m = re.match(r"^([A-Z]{2,})(?=[A-Z][a-z]|$)", parte)
    if m:
        prefijo = m.group(1).lower()
        return prefijo + parte[len(prefijo):]
    return parte[0].lower() + parte[1:]


def es_palabra_reservada_java(nombre: str) -> bool:
    limpio = re.sub(r"[^A-Za-z0-9_]", "", _sin_acentos(nombre).strip()).lower()
    return limpio in PALABRAS_RESERVADAS_JAVA


def a_identificador_java(nombre: str, pascal: bool = True) -> str:
    limpio = re.sub(r"[^A-Za-z0-9_ ]", "", _sin_acentos(nombre).strip())
    if not limpio:
        return "Entidad" if pascal else "campo"
    partes = [p for p in re.split(r"[\s_]+", limpio) if p]
    if not partes:
        return "Entidad" if pascal else "campo"
    if pascal:
        res = "".join(_segmento_pascal(p) for p in partes)
    else:
        res = _segmento_camel_inicial(partes[0]) + "".join(_segmento_pascal(p) for p in partes[1:])
    if res[0].isdigit():
        res = ("E" if pascal else "c") + res
    if res.lower() in PALABRAS_RESERVADAS_JAVA:
        res = f"Entidad{res[0].upper()}{res[1:]}" if pascal else f"{res}Valor"
    return res


def a_snake_case(nombre: str) -> str:
    base = _sin_acentos(nombre or "tabla").strip()
    s1 = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", base)
    s2 = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1)
    limpio = re.sub(r"[^a-zA-Z0-9_]+", "_", s2).strip("_").lower()
    return limpio or "entidad"


def pluralizar_recurso(snake: str) -> str:
    if snake.endswith(("s", "x", "z")):
        return snake if snake.endswith("s") else f"{snake[:-1]}ces"
    if snake.endswith(("a", "e", "i", "o", "u")):
        return f"{snake}s"
    return f"{snake}es"


def tipo_java_para(
    tipo_uml: str,
    nombres_enums: set[str],
    nombre_campo: str = "",
) -> tuple[str, bool]:
    limpio = (tipo_uml or "String").strip()
    if limpio in nombres_enums:
        return limpio, True
    java = MAPA_JAVA.get(limpio.lower())
    if java == "Double" and any(k in (nombre_campo or "").lower() for k in CAMPOS_MONETARIOS):
        return "BigDecimal", False
    if java:
        return java, False
    return "String", False


def validaciones_jakarta(nombre_campo: str, tipo_java: str, es_nulo: bool, es_pk: bool) -> tuple[str, ...]:
    if es_pk:
        return ()
    anots: list[str] = []
    if not es_nulo:
        if tipo_java == "String":
            anots.append("@NotBlank")
        else:
            anots.append("@NotNull")
    low = nombre_campo.lower()
    if tipo_java == "String" and ("correo" in low or "email" in low):
        anots.append("@Email")
    if tipo_java in {"Integer", "Long", "Double", "BigDecimal"} and any(
        k in low for k in (*CAMPOS_MONETARIOS, "cantidad", "stock", "edad")
    ):
        anots.append("@PositiveOrZero")
    return tuple(anots)


def valor_ejemplo_para(
    nombre_campo: str,
    tipo_java: str,
    es_enum: bool,
    enum_valores: dict[str, tuple[str, ...]],
    idx: int = 1,
) -> tuple[str, object]:
    """Devuelve `(literal_sql, valor_json)` coherentes para `data.sql` y Postman."""
    if es_enum:
        vals = enum_valores.get(tipo_java) or ("ACTIVO",)
        val = vals[(idx - 1) % len(vals)]
        return f"'{val}'", val
    low = nombre_campo.lower()
    if tipo_java == "UUID":
        val = f"00000000-0000-4000-8000-0000000000{idx:02d}"
        return f"'{val}'", val
    if tipo_java == "String":
        if "correo" in low or "email" in low:
            v = f"demo{idx}@ejemplo.com"
        elif "codigo" in low or "sku" in low:
            v = f"COD-00{idx}"
        elif "estado" in low:
            v = "ACTIVO"
        else:
            v = f"{nombre_campo.capitalize()} {idx}"
        return f"'{v}'", v
    if tipo_java in {"Integer", "Long"}:
        return str(10 * idx), 10 * idx
    if tipo_java in {"Double", "BigDecimal"}:
        val_num = round(25.5 * idx, 2)
        return str(val_num), val_num
    if tipo_java == "Boolean":
        return "TRUE", True
    if tipo_java == "LocalDate":
        v = f"2026-05-0{min(idx, 9)}"
        return f"'{v}'", v
    if tipo_java == "LocalDateTime":
        v = f"2026-05-0{min(idx, 9)}T10:00:00"
        return f"'{v}'", v
    return f"'valor_{idx}'", f"valor_{idx}"


def es_multiplicidad_multiple(mult: str | None) -> bool:
    m = (mult or "").strip()
    return "*" in m or "n" in m.lower() or m.endswith("..")


def _escapar_java(texto: str) -> str:
    return (
        (texto or "")
        .replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\r", " ")
        .replace("\n", " ")
        .strip()
    )


def _getter_java(campo: str) -> str:
    return f"entidad.get{campo[0].upper()}{campo[1:]}()"


def _setter_java(campo: str) -> str:
    return f"entidad.set{campo[0].upper()}{campo[1:]}"


def _numero_literal(raw: str) -> float | None:
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


def compilar_reglas_metodo_java(
    *,
    reglas_negocio: list[dict],
    precondiciones: list[str],
    postcondiciones: list[str],
    atributos_por_camel: dict[str, tuple[str, bool]],  # campo -> (tipo_java, es_enum)
    parametros_por_nombre: dict[str, str],  # nombre -> tipo_java
    enum_valores: dict[str, tuple[str, ...]],
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Traduce reglas verificables, precondiciones y postcondiciones UML a sentencias Java seguras.

    Las reglas declarativas válidas generan guardias `IllegalStateException` (HTTP 409)
    o mutaciones de estado en `entidad`; la prosa libre queda como comentario sin romper compilación.
    """
    sentencias: list[str] = []
    enums_usados: list[str] = []
    campos_validados: set[str] = set()
    idx = 0

    def _usar_enum(nombre_enum: str) -> None:
        if nombre_enum not in enums_usados:
            enums_usados.append(nombre_enum)

    def _resolver_campo(raw: str) -> tuple[str, str, bool, bool] | None:
        """Devuelve (nombre_java, tipo_java, es_enum, es_parametro) o None."""
        cand = a_identificador_java(raw, pascal=False)
        if cand in parametros_por_nombre:
            return cand, parametros_por_nombre[cand], False, True
        if cand in atributos_por_camel:
            tipo_j, es_en = atributos_por_camel[cand]
            return cand, tipo_j, es_en, False
        for k, t in parametros_por_nombre.items():
            if k.lower() == cand.lower():
                return k, t, False, True
        for k, (t, es_en) in atributos_por_camel.items():
            if k.lower() == cand.lower():
                return k, t, es_en, False
        return None

    # 1. Reglas estructuradas (`ReglaNegocioMetodo`: required, range, length, pattern, state_transition)
    for regla in reglas_negocio or []:
        if not isinstance(regla, dict):
            continue
        tipo = str(regla.get("tipo") or "").strip().lower()
        desc = _escapar_java(str(regla.get("descripcion") or regla.get("codigo") or "Regla de negocio incumplida."))
        campos = [str(c) for c in (regla.get("campos") or []) if str(c).strip()]
        minimo = _numero_literal(regla.get("minimo"))
        maximo = _numero_literal(regla.get("maximo"))

        for campo_raw in campos:
            info = _resolver_campo(campo_raw)
            if not info:
                continue
            campo, tipo_j, es_en, es_param = info
            idx += 1
            if tipo == "required":
                campos_validados.add(campo.lower())
                if es_param:
                    sentencias.append(
                        f'if (entrada.get("{campo}") == null || String.valueOf(entrada.get("{campo}")).isBlank()) '
                        f'{{ throw new IllegalStateException("{desc}"); }}'
                    )
                elif tipo_j == "String":
                    sentencias.append(
                        f'if ({_getter_java(campo)} == null || {_getter_java(campo)}.isBlank()) '
                        f'{{ throw new IllegalStateException("{desc}"); }}'
                    )
                else:
                    sentencias.append(
                        f'if ({_getter_java(campo)} == null) {{ throw new IllegalStateException("{desc}"); }}'
                    )
            elif tipo == "length" and (minimo is not None or maximo is not None):
                campos_validados.add(campo.lower())
                var_txt = f"txtRegla{idx}"
                if es_param:
                    sentencias.append(
                        f'String {var_txt} = entrada.get("{campo}") == null ? "" : String.valueOf(entrada.get("{campo}")).trim();'
                    )
                elif tipo_j == "String":
                    sentencias.append(
                        f'String {var_txt} = {_getter_java(campo)} == null ? "" : {_getter_java(campo)}.trim();'
                    )
                else:
                    continue
                conds = []
                if minimo is not None:
                    conds.append(f"{var_txt}.length() < {int(minimo)}")
                if maximo is not None:
                    conds.append(f"{var_txt}.length() > {int(maximo)}")
                sentencias.append(f'if ({" || ".join(conds)}) {{ throw new IllegalStateException("{desc}"); }}')
            elif tipo == "range" and (minimo is not None or maximo is not None):
                campos_validados.add(campo.lower())
                var_num = f"numRegla{idx}"
                if es_param:
                    var_raw = f"rawRegla{idx}"
                    sentencias.append(f'Object {var_raw} = entrada.get("{campo}");')
                    sentencias.append(
                        f'if (!({var_raw} instanceof Number)) {{ throw new IllegalStateException("{desc}"); }}'
                    )
                    sentencias.append(f"double {var_num} = ((Number) {var_raw}).doubleValue();")
                elif tipo_j in {"Integer", "Long", "Double", "BigDecimal"}:
                    sentencias.append(
                        f'if ({_getter_java(campo)} == null) {{ throw new IllegalStateException("{desc}"); }}'
                    )
                    sentencias.append(f"double {var_num} = {_getter_java(campo)}.doubleValue();")
                else:
                    continue
                conds = []
                if minimo is not None:
                    conds.append(f"{var_num} < {minimo}")
                if maximo is not None:
                    conds.append(f"{var_num} > {maximo}")
                sentencias.append(f'if ({" || ".join(conds)}) {{ throw new IllegalStateException("{desc}"); }}')
            elif tipo == "pattern" and regla.get("expresion"):
                patron = str(regla.get("expresion"))
                try:
                    re.compile(patron)
                except re.error:
                    continue
                campos_validados.add(campo.lower())
                patron_j = _escapar_java(patron)
                if es_param:
                    sentencias.append(
                        f'if (!String.valueOf(entrada.getOrDefault("{campo}", "")).matches("{patron_j}")) '
                        f'{{ throw new IllegalStateException("{desc}"); }}'
                    )
                elif tipo_j == "String":
                    sentencias.append(
                        f'if ({_getter_java(campo)} == null || !{_getter_java(campo)}.matches("{patron_j}")) '
                        f'{{ throw new IllegalStateException("{desc}"); }}'
                    )
            elif tipo == "state_transition" and not es_param and es_en:
                valores = enum_valores.get(tipo_j, ())
                desc_up = str(regla.get("descripcion") or "").upper()
                encontrados = [v for v in valores if re.search(rf"\b{re.escape(v)}\b", desc_up)]
                if len(encontrados) == 1:
                    campos_validados.add(campo.lower())
                    _usar_enum(tipo_j)
                    sentencias.append(
                        f'if ({_getter_java(campo)} != {tipo_j}.{encontrados[0]}) '
                        f'{{ throw new IllegalStateException("{desc}"); }}'
                    )

    # 2. Precondiciones declarativas (`0 <= nota <= 100`, `total > 0`, `estado == BORRADOR`, `campo != null`)
    for pre in precondiciones or []:
        pre_limpia = str(pre or "").strip()
        if not pre_limpia:
            continue
        desc = _escapar_java(f"Precondición incumplida: {pre_limpia}")
        m_rango = re.fullmatch(
            r"(-?\d+(?:\.\d+)?)\s*<=\s*([A-Za-z_][A-Za-z0-9_]*)\s*<=\s*(-?\d+(?:\.\d+)?)",
            pre_limpia,
        )
        if m_rango:
            info = _resolver_campo(m_rango.group(2))
            if info and info[0].lower() not in campos_validados:
                campo, tipo_j, _, es_param = info
                lo, hi = float(m_rango.group(1)), float(m_rango.group(3))
                idx += 1
                var_num = f"preNum{idx}"
                if es_param:
                    var_raw = f"preRaw{idx}"
                    sentencias.append(f'Object {var_raw} = entrada.get("{campo}");')
                    sentencias.append(
                        f'if (!({var_raw} instanceof Number)) {{ throw new IllegalStateException("{desc}"); }}'
                    )
                    sentencias.append(f"double {var_num} = ((Number) {var_raw}).doubleValue();")
                    sentencias.append(
                        f'if ({var_num} < {lo} || {var_num} > {hi}) {{ throw new IllegalStateException("{desc}"); }}'
                    )
                    continue
                if tipo_j in {"Integer", "Long", "Double", "BigDecimal"}:
                    sentencias.append(
                        f'if ({_getter_java(campo)} == null || {_getter_java(campo)}.doubleValue() < {lo} '
                        f'|| {_getter_java(campo)}.doubleValue() > {hi}) {{ throw new IllegalStateException("{desc}"); }}'
                    )
                    continue

        m_cmp = re.fullmatch(
            r"([A-Za-z_][A-Za-z0-9_]*)\s*(==|!=|>=|<=|>|<)\s*([A-Za-z0-9_.\"'-]+)",
            pre_limpia,
        )
        if m_cmp:
            info = _resolver_campo(m_cmp.group(1))
            op = m_cmp.group(2)
            val_raw = m_cmp.group(3).strip("\"'")
            if info and info[0].lower() not in campos_validados:
                campo, tipo_j, es_en, es_param = info
                idx += 1
                num_val = _numero_literal(val_raw)
                if op in {">", ">=", "<", "<="} and num_val is not None:
                    inv = {">": "<=", ">=": "<", "<": ">=", "<=": ">"}[op]
                    if es_param:
                        var_raw = f"preRaw{idx}"
                        sentencias.append(f'Object {var_raw} = entrada.get("{campo}");')
                        sentencias.append(
                            f'if (!({var_raw} instanceof Number) || ((Number) {var_raw}).doubleValue() {inv} {num_val}) '
                            f'{{ throw new IllegalStateException("{desc}"); }}'
                        )
                        continue
                    if tipo_j in {"Integer", "Long", "Double", "BigDecimal"}:
                        sentencias.append(
                            f'if ({_getter_java(campo)} == null || {_getter_java(campo)}.doubleValue() {inv} {num_val}) '
                            f'{{ throw new IllegalStateException("{desc}"); }}'
                        )
                        continue
                elif op in {"==", "!="} and not es_param:
                    if val_raw.lower() == "null":
                        cond = f"{_getter_java(campo)} != null" if op == "==" else f"{_getter_java(campo)} == null"
                        sentencias.append(f'if ({cond}) {{ throw new IllegalStateException("{desc}"); }}')
                        continue
                    if es_en and val_raw.upper() in enum_valores.get(tipo_j, ()):
                        _usar_enum(tipo_j)
                        inv_eq = "!=" if op == "==" else "=="
                        sentencias.append(
                            f'if ({_getter_java(campo)} {inv_eq} {tipo_j}.{val_raw.upper()}) '
                            f'{{ throw new IllegalStateException("{desc}"); }}'
                        )
                        continue
                    if tipo_j == "Boolean" and val_raw.lower() in {"true", "false"}:
                        lit = val_raw.lower()
                        cond = (
                            f"!Boolean.valueOf({lit}).equals({_getter_java(campo)})"
                            if op == "=="
                            else f"Boolean.valueOf({lit}).equals({_getter_java(campo)})"
                        )
                        sentencias.append(f'if ({cond}) {{ throw new IllegalStateException("{desc}"); }}')
                        continue
                    if tipo_j == "String":
                        val_j = _escapar_java(val_raw)
                        cond = (
                            f'!"{val_j}".equals({_getter_java(campo)})'
                            if op == "=="
                            else f'"{val_j}".equals({_getter_java(campo)})'
                        )
                        sentencias.append(f'if ({cond}) {{ throw new IllegalStateException("{desc}"); }}')
                        continue

        sentencias.append(f"// Precondición declarada en UML: {_escapar_java(pre_limpia)}")

    # 3. Postcondiciones declarativas (`estado = CONFIRMADO`, `activo = false`, `stock = 0`)
    for post in postcondiciones or []:
        post_limpia = str(post or "").strip()
        if not post_limpia:
            continue
        m_asig = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([A-Za-z0-9_.\"'-]+)", post_limpia)
        if m_asig:
            info = _resolver_campo(m_asig.group(1))
            val_raw = m_asig.group(2).strip("\"'")
            if info and not info[3]:
                campo, tipo_j, es_en, _ = info
                if es_en and val_raw.upper() in enum_valores.get(tipo_j, ()):
                    _usar_enum(tipo_j)
                    sentencias.append(f"{_setter_java(campo)}({tipo_j}.{val_raw.upper()});")
                    continue
                if tipo_j == "String":
                    sentencias.append(f'{_setter_java(campo)}("{_escapar_java(val_raw)}");')
                    continue
                if tipo_j == "Boolean" and val_raw.lower() in {"true", "false"}:
                    sentencias.append(f"{_setter_java(campo)}({val_raw.lower()});")
                    continue
                num_val = _numero_literal(val_raw)
                if num_val is not None:
                    if tipo_j == "Integer":
                        sentencias.append(f"{_setter_java(campo)}({int(num_val)});")
                        continue
                    if tipo_j == "Long":
                        sentencias.append(f"{_setter_java(campo)}({int(num_val)}L);")
                        continue
                    if tipo_j == "Double":
                        sentencias.append(f"{_setter_java(campo)}({num_val});")
                        continue
                    if tipo_j == "BigDecimal":
                        sentencias.append(f'{_setter_java(campo)}(new java.math.BigDecimal("{val_raw}"));')
                        continue

        sentencias.append(f"// Postcondición declarada en UML: {_escapar_java(post_limpia)}")

    return tuple(sentencias), tuple(enums_usados)
