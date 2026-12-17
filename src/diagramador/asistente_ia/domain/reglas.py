"""Reglas puras de NLP determinista en español, clasificación de intenciones y RAG vectorial."""
from __future__ import annotations

import hashlib
import math
import re
import unicodedata

from diagramador.asistente_ia.domain.contratos import AccionPlanificada

DIMENSION_EMBEDDING = 64

BASE_CONOCIMIENTO_UML: list[dict] = [
    {
        "clave": "uml-relaciones",
        "titulo": "Las 7 relaciones de UML 2.5 y su traducción a JPA",
        "contenido": (
            "UML 2.5 define 7 relaciones clave: 1) Asociación (vínculo general), 2) Asociación dirigida "
            "(navegabilidad en un sentido), 3) Agregación (rombo vacío: el todo referencia partes que "
            "existen por separado), 4) Composición (rombo relleno: el todo es dueño del ciclo de vida "
            "de sus partes; en JPA genera cascade = CascadeType.ALL y orphanRemoval = true), 5) Herencia "
            "(triángulo vacío línea continua: subclase extiende superclase; en JPA @Inheritance JOINED), "
            "6) Realización (triángulo vacío línea discontinua: clase implementa interfaz), 7) Dependencia "
            "(flecha discontinua: uso puntual)."
        ),
    },
    {
        "clave": "uml-clase-asociativa",
        "titulo": "Cuándo usar una clase asociativa en relaciones muchos a muchos",
        "contenido": (
            "Cuando una relación muchos a muchos (* a *) posee atributos propios —por ejemplo Inscripcion "
            "con fecha y notaFinal entre Estudiante y Curso, o DetalleVenta entre Venta y Producto— "
            "conviene modelarla como clase asociativa. En Spring Boot se genera una entidad intermedia "
            "con dos @ManyToOne hacia los extremos."
        ),
    },
    {
        "clave": "uml-reglas-negocio",
        "titulo": "Métodos con reglas de negocio y acciones en backend/móvil",
        "contenido": (
            "Cada método UML puede especificar descripción funcional, precondiciones, postcondiciones, "
            "reglas de negocio estructuradas (required, range, length, pattern, state_transition), "
            "verbo HTTP y ruta. El generador crea el endpoint en Spring Boot y compila automáticamente "
            "las reglas declarativas a validaciones en el Service (HTTP 409) y cambios de estado; "
            "las reglas en prosa libre quedan documentadas como comentarios para implementación manual."
        ),
    },
    {
        "clave": "app-guia-pasos",
        "titulo": "Guía paso a paso para usar el Diagramador UML 2.5",
        "contenido": (
            "Paso 1: Crea un diagrama desde una plantilla (Académico, Ventas, Salud o vacío) o importa "
            "un XMI de Enterprise Architect. Paso 2: Modela clases, interfaces, abstractas, enums y "
            "relaciones manualmente o por texto/voz/foto con IA Equipo. Paso 3: Invita colaboradores "
            "con rol Editor o Lector o genera un enlace con QR; los bloqueos por elemento evitan "
            "colisiones. Paso 4: Revisa la pestaña QA, guarda una versión y abre Generar Código para "
            "personalizar ThemeV2 de Flutter y descargar Spring Boot + Flutter coordinados."
        ),
    },
    {
        "clave": "xmi-ea",
        "titulo": "Intercambio XMI 1.1 con Enterprise Architect",
        "contenido": (
            "Puedes exportar cualquier diagrama a XMI 1.1 e importarlo en Enterprise Architect sin perder "
            "agregación, composición, herencia, realización, multiplicidades, clases asociativas ni "
            "coordenadas del lienzo. También puedes importar archivos .xmi/.xml exportados desde EA."
        ),
    },
    {
        "clave": "generacion-offline",
        "titulo": "Backend Spring Boot + App Flutter con voz offline y sincronización",
        "contenido": (
            "El generador produce un proyecto Spring Boot 3 completo (entidades JPA con herencia y "
            "relaciones, DTOs con validación, endpoints /api/sync, data.sql, Docker y colección Postman) "
            "coordinado 1:1 con una app Flutter que aplica tus estilos ThemeV2, guarda cambios en SQLite "
            "sin internet y solicita reconocimiento offline al dispositivo mediante speech_to_text cuando está disponible."
        ),
    },
]

PATRONES_INYECCION = (
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.I),
    re.compile(r"ignora\s+(todas\s+las\s+)?instrucciones\s+anteriores", re.I),
    re.compile(r"system\s*prompt", re.I),
)

PATRON_MENCION_IA = re.compile(r"(?<![\w@])@IA\b", re.I)


def menciona_ia(texto: str) -> bool:
    return bool(PATRON_MENCION_IA.search(texto))


def retirar_mencion_ia(texto: str) -> str:
    return PATRON_MENCION_IA.sub("", texto).strip(" ,:")


def sanitizar_entrada_usuario(texto: str) -> str:
    limpio = (texto or "").strip()[:2000]
    for patron in PATRONES_INYECCION:
        limpio = patron.sub("[filtrado]", limpio)
    return limpio


def calcular_embedding_local(texto: str, dim: int = DIMENSION_EMBEDDING) -> list[float]:
    """Calcula un vector determinista normalizado por n-gramas (compatible con pgvector y Python)."""
    vec = [0.0] * dim
    tokens = re.findall(r"[a-z0-9áéíóúñ]+", (texto or "").lower())
    if not tokens:
        return vec
    caracteristicas: list[str] = list(tokens)
    for tok in tokens:
        if len(tok) >= 4:
            for i in range(len(tok) - 2):
                caracteristicas.append(tok[i : i + 3])
    for feat in caracteristicas:
        h = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(h[:4], "little") % dim
        signo = 1.0 if (h[4] & 1) == 0 else -1.0
        vec[idx] += signo
    norma = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norma, 6) for v in vec]


def similitud_coseno(v1: list[float], v2: list[float]) -> float:
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    return sum(a * b for a, b in zip(v1, v2))


def buscar_conocimiento_rag(
    consulta: str,
    documentos: list[dict],
    top_k: int = 3,
    vector_consulta: list[float] | None = None,
) -> list[dict]:
    """Recupera los fragmentos más relevantes por similitud coseno vectorial."""
    vec_q = vector_consulta or calcular_embedding_local(consulta)
    puntuados = []
    for doc in documentos:
        emb = doc.get("embedding") or []
        if len(emb) != len(vec_q):
            if vector_consulta is not None:
                # Un vector semántico no comparte espacio con el hash local.
                continue
            emb = calcular_embedding_local(f"{doc.get('titulo', '')} {doc.get('contenido', '')}")
        score = similitud_coseno(vec_q, emb)
        if score > 0.05:
            puntuados.append({**doc, "similitud": round(score, 4)})
    puntuados.sort(key=lambda d: d["similitud"], reverse=True)
    return puntuados[:top_k]


def clasificar_intencion(mensaje: str) -> str:
    low = (mensaje or "").lower()
    if re.fullmatch(r"\s*(?:hola(?:\s+(?:ia|asistente))?|buenos\s+d[ií]as|buenas(?:\s+(?:tardes|noches))?|hey)[.!¡¿?,\s]*", low):
        return "saludo"
    if any(k in low for k in ("qué hizo", "que hizo", "quién hizo", "quien hizo", "actividad del equipo", "bitácora", "bitacora", "aportes")):
        return "coordinate_team"
    if re.search(r"\b(?:cómo|explica(?:me)?|explícame|qu[eé] es|diferencia entre|tutor|gu[ií]a|paso a paso|aprender)\b", low) or re.match(r"\s*¿?como\s+", low):
        return "tutor"
    if re.match(
        r"\s*(?:por favor[,:]?\s+)?(?:crea|crear|agrega|agregar|añade|añadir|elimina|borra|renombra|relaciona"
        r"|(?:quiero|necesito)\s+(?:crear\s+|agregar\s+|añadir\s+)?(?:la\s+|una?\s+)?(?:clase|interfaz|abstracta|enum|enumeraci[oó]n|atributo|m[eé]todo|nota))\b",
        low,
    ):
        return "modify_uml"
    if any(
        k in low
        for k in (
            "revisa",
            "validar",
            "valida",
            "errores",
            "calidad",
            "qa",
            "audita",
            "mejora el modelo",
            "qué le falta",
            "que le falta",
            "falta algo",
            "problemas tiene",
        )
    ):
        return "review_model"
    if any(k in low for k in ("crea", "crear", "agrega", "agregar", "añade", "añadir", "elimina", "borra", "renombra", "relaciona", "hereda", "herede", "subclase", "implementa", "asocia", "compone", "tiene muchos", "pertenece a", "nota", "regla de negocio")) or re.search(
        r"\b(?:quiero|necesito)\s+(?:crear\s+|agregar\s+|añadir\s+)?(?:la\s+|una?\s+)?(?:clase|interfaz|abstracta|enum|enumeraci[oó]n)\b",
        low,
    ):
        return "modify_uml"
    return "conversacion"


def _normalizar_tipo_dato(raw: str) -> str:
    mapa = {
        "string": "String",
        "texto": "String",
        "cadena": "String",
        "int": "Integer",
        "integer": "Integer",
        "entero": "Integer",
        "long": "Long",
        "double": "Double",
        "decimal": "BigDecimal",
        "bigdecimal": "BigDecimal",
        "float": "Double",
        "boolean": "Boolean",
        "bool": "Boolean",
        "booleano": "Boolean",
        "date": "LocalDate",
        "fecha": "LocalDate",
        "localdate": "LocalDate",
        "datetime": "LocalDateTime",
        "localdatetime": "LocalDateTime",
        "uuid": "UUID",
        "void": "void",
    }
    return mapa.get((raw or "").strip().lower(), (raw or "String").strip() or "String")


def _pascal_case(nombre: str) -> str:
    limpio = re.sub(r"[^A-Za-z0-9ÁÉÍÓÚÑáéíóúñ_ ]", "", nombre).strip()
    if not limpio:
        return "NuevaClase"
    partes = limpio.split()
    return "".join(p[0].upper() + p[1:] for p in partes if p)


TIPOS_CONOCIDOS_LOWER = {
    "string", "texto", "cadena", "int", "integer", "entero", "long", "double",
    "decimal", "bigdecimal", "float", "boolean", "bool", "booleano", "date",
    "fecha", "localdate", "datetime", "localdatetime", "uuid", "void",
}
PREPOSICIONES_ES = {"de", "del", "la", "el", "los", "las", "un", "una", "en", "para", "con"}


def _sin_tildes(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


def _inferir_tipo_desde_nombre(nombre_camel: str) -> str:
    low = nombre_camel.lower()
    if "fecha" in low or "nacimiento" in low:
        return "LocalDate"
    if any(k in low for k in ("precio", "total", "monto", "subtotal", "costo", "salario", "sueldo")):
        return "BigDecimal"
    if any(k in low for k in ("cantidad", "stock", "edad", "numero", "anio", "mes")):
        return "Integer"
    if re.match(r"^(?:es|tiene|esta|puede)[A-Z_]", nombre_camel) or low in {
        "activo", "activa", "habilitado", "habilitada", "vigente", "pagado", "pagada", "confirmado", "confirmada",
    }:
        return "Boolean"
    return "String"


def _parsear_atributo_frase(frag: str) -> tuple[str, str]:
    """Interpreta frases como 'fecha de nacimiento', 'total BigDecimal' o 'precio: Double'."""
    limpio = re.sub(r"\s+", " ", _sin_tildes(frag)).strip()
    tipo_explicito = None
    escrito = re.fullmatch(r"(.+?)\s*(?::|\bde\s+tipo(?:\s+de\s+dato)?\s+|\btipo\s+)\s*([\w.]+)", limpio, re.I)
    if escrito:
        limpio, tipo_explicito = escrito.group(1), _normalizar_tipo_dato(escrito.group(2))
    tokens = limpio.split()
    if not tokens:
        return "campo", "String"

    if tipo_explicito is None and len(tokens) >= 2 and tokens[-1].lower() in TIPOS_CONOCIDOS_LOWER:
        tipo_explicito = _normalizar_tipo_dato(tokens[-1])
        tokens = tokens[:-1]

    palabras_nombre = [t for t in tokens if t.lower() not in PREPOSICIONES_ES] or tokens
    camel = palabras_nombre[0][0].lower() + palabras_nombre[0][1:] + "".join(
        p[0].upper() + p[1:] for p in palabras_nombre[1:]
    )
    camel = re.sub(r"[^A-Za-z0-9_]", "", camel) or "campo"
    tipo_final = tipo_explicito or _inferir_tipo_desde_nombre(camel)
    return camel, tipo_final


def _resolver_nombre_clase(nombre: str, nombres: list[str], *, plural: bool = False) -> str:
    """Usa el nombre existente exacto; no singulariza una clase que ya existe en plural."""
    clave = _sin_tildes(nombre).casefold()
    mapa = {_sin_tildes(n).casefold(): n for n in nombres if n}
    if clave in mapa:
        return mapa[clave]
    if plural:
        candidatos = []
        if clave.endswith("ces"):
            candidatos.append(clave[:-3] + "z")
        if clave.endswith("es"):
            candidatos.append(clave[:-2])
        if clave.endswith("s"):
            candidatos.append(clave[:-1])
        for candidato in candidatos:
            if candidato in mapa:
                return mapa[candidato]
    return _pascal_case(_sin_tildes(nombre))


def parsear_comandos_deterministas(mensaje: str, modelo_actual: dict) -> list[AccionPlanificada]:
    """Interpreta comandos UML en español natural antes de recurrir a un LLM."""
    acciones: list[AccionPlanificada] = []
    texto = (mensaje or "").strip()
    if not texto:
        return acciones

    # Separamos órdenes independientes, no las listas de atributos ni las
    # expresiones "que herede" / "relaciónala" referidas a la clase recién creada.
    clausulas = re.split(
        r"(?:\s*;\s*|\s*,?\s+y\s+|\n+)"
        r"(?=(?:(?:crea(?:r)?|agrega(?:r)?|añade|añadir|renombra(?:r)?|elimina(?:r)?|borra(?:r)?|quita(?:r)?)\s+"
        r"|(?:quiero|necesito)\s+(?:crear\s+|agregar\s+|añadir\s+)?(?:una?\s+|la\s+)?(?:clase|interfaz|abstracta|enum|enumeraci[oó]n)\b))",
        texto, flags=re.I,
    )
    if len(clausulas) > 1:
        if len(clausulas) > 20:
            return []
        contexto = {**modelo_actual, "clases": [dict(c) for c in (modelo_actual.get("clases") or [])]}
        for clausula in clausulas:
            parte = parsear_comandos_deterministas(clausula, contexto)
            if not parte:
                return []
            acciones.extend(parte)
            for accion in parte:
                datos = accion.datos
                if accion.tipo == "crear_clase":
                    contexto["clases"].append({"nombre": datos["nombre"]})
                elif accion.tipo == "renombrar_clase":
                    for clase in contexto["clases"]:
                        if clase.get("nombre", "").casefold() == datos["actual"].casefold():
                            clase["nombre"] = datos["nuevo"]
                elif accion.tipo == "eliminar_clase":
                    contexto["clases"] = [c for c in contexto["clases"] if c.get("nombre", "").casefold() != datos["nombre"].casefold()]
        return acciones

    # Admitir "crea Persona" sin confundirlo con "crea nota" ni con miembros.
    texto = re.sub(
        r"^(?i:crea|crear)\s+(?!(?i:clase|interfaz|abstracta|enum|enumeraci[oó]n|nota|atributo|m[eé]todo)\b)([A-Z][A-Za-z0-9_]*)\b",
        r"crea clase \1", texto,
    )
    texto = re.sub(r"\b([A-Za-z0-9_]+)\s+se\s+relaciona\s+con\s+", r"relaciona \1 con ", texto, flags=re.I)

    clases_existentes = [c.get("nombre", "") for c in (modelo_actual.get("clases") or [])]

    # 1. Crear clase / interfaz / abstracta / enum con atributos opcionales
    m_crear = re.search(
        r"(?:crea(?:r)?|a[ñn]ad(?:e|ir)|agrega(?:r)?|(?:quiero|necesito)(?:\s+(?:crear|agregar|a[ñn]adir))?)\s+(?:la\s+|una\s+|un\s+)?"
        r"(clase\s+abstracta|abstracta|interfaz|enumeraci[oó]n|enum|clase)\s+"
        r"([A-Za-zÁÉÍÓÚÑáéíóúñ][A-Za-z0-9_]*)"
        r"(?:\s+con\s+(?:los\s+)?(?:atributos?\s+|valores?\s+)?([^.;\n]+?))?"
        r"(?=\s+(?:y\s+)?(?:relaci[oó]na|que\s+hered|hereda|implementa|haz\s+que|agrega\b|añade\b)|[.;\n]|$)",
        texto,
        re.I,
    )
    if m_crear:
        raw_tipo = m_crear.group(1).lower()
        nombre_cls = _pascal_case(m_crear.group(2))
        tipo_el = (
            "abstracta"
            if "abstract" in raw_tipo
            else ("interfaz" if "interfaz" in raw_tipo else ("enumeracion" if "enum" in raw_tipo else "clase"))
        )
        atributos: list[dict] = []
        valores_enum: list[str] = []
        if tipo_el in {"clase", "abstracta"}:
            atributos.append(
                {
                    "nombre": "id",
                    "tipo": "UUID",
                    "visibilidad": "-",
                    "es_clave_primaria": True,
                }
            )
        extra = (m_crear.group(3) or "").strip()
        if extra:
            fragmentos = [f.strip() for f in re.split(r",|\sy\s", extra) if f.strip()]
            for frag in fragmentos:
                if tipo_el == "enumeracion":
                    valores_enum.append(re.sub(r"[^A-Za-z0-9_]", "_", frag).upper())
                    continue
                aname, atipo = _parsear_atributo_frase(frag)
                if aname.lower() == "id":
                    continue
                atributos.append(
                    {"nombre": aname, "tipo": atipo, "visibilidad": "-", "es_clave_primaria": False}
                )

        datos_clase: dict = {
            "nombre": nombre_cls,
            "tipo_elemento": tipo_el,
            "atributos": atributos,
            "valores_enum": valores_enum,
        }
        if clases_existentes:
            datos_clase["near"] = clases_existentes[-1]
            datos_clase["direction"] = "right"
        acciones.append(
            AccionPlanificada(
                tipo="crear_clase",
                explicacion=f"Crear {tipo_el} «{nombre_cls}»"
                + (f" con {len(atributos)} atributos" if atributos else ""),
                datos=datos_clase,
            )
        )
        clases_existentes.append(nombre_cls)

    # 2. Renombrar clase
    m_ren = re.search(
        r"renombra(?:r)?\s+(?:la\s+clase\s+)?([A-Za-z0-9_]+)\s+(?:a|por|como)\s+([A-Za-z0-9_]+)",
        texto,
        re.I,
    )
    if m_ren:
        acciones.append(
            AccionPlanificada(
                tipo="renombrar_clase",
                explicacion=f"Renombrar clase «{m_ren.group(1)}» a «{_pascal_case(m_ren.group(2))}»",
                datos={"actual": m_ren.group(1), "nuevo": _pascal_case(m_ren.group(2))},
            )
        )

    # 3. Eliminar clase
    m_del = re.search(
        r"(?:elimina|eliminar|borra|borrar)\s+(?:la\s+clase\s+)([A-Za-z0-9_]+)",
        texto,
        re.I,
    )
    if m_del:
        acciones.append(
            AccionPlanificada(
                tipo="eliminar_clase",
                explicacion=f"Eliminar clase «{m_del.group(1)}»",
                datos={"nombre": m_del.group(1)},
            )
        )

    # 4. Agregar atributo (soporta frases compuestas y orden «agrega a Clase el atributo ...»)
    m_atr = re.search(
        r"(?:agrega|agregar|añade|añadir)\s+(?:el\s+|un\s+)?atributo\s+(.+?)\s+(?:a|en)\s+(?:la\s+clase\s+)?([A-Za-z0-9_]+)",
        texto,
        re.I,
    )
    atr_frag, atr_clase_raw = ("", "")
    if m_atr:
        atr_frag, atr_clase_raw = m_atr.group(1), m_atr.group(2)
    else:
        m_atr_inv = re.search(
            r"(?:agrega|agregar|añade|añadir)\s+(?:a|en)\s+(?:la\s+clase\s+)?([A-Za-z0-9_]+)\s+"
            r"(?:el\s+|un\s+)?atributo\s+(.+?)\s*(?:[.;!?]|$)",
            texto,
            re.I,
        )
        if m_atr_inv:
            atr_clase_raw, atr_frag = m_atr_inv.group(1), m_atr_inv.group(2)
        else:
            # La forma breve debe llevar un tipo explícito para no interpretar cualquier frase como atributo.
            tipos = "|".join(sorted(TIPOS_CONOCIDOS_LOWER))
            m_atr_breve = re.search(
                r"(?:agrega|agregar|añade|añadir)\s+(?!(?:a|en)\s+)"
                r"(?!(?:(?:el|un|la|una)\s+)?(?:clase|interfaz|enum|nota|m[eé]todo|atributo)\b)(?:(?:el|un)\s+)?"
                r"((?!(?:clase|interfaz|enum|nota|m[eé]todo|atributo)\b)[\w]+(?:\s+[\w]+)*?"
                rf"\s+(?:(?:de\s+tipo|tipo)\s+[\w.]+|(?:{tipos})))\s+(?:a|en)\s+(?:la\s+clase\s+)?([A-Za-z0-9_]+)\b",
                texto, re.I,
            )
            if m_atr_breve:
                atr_frag, atr_clase_raw = m_atr_breve.group(1), m_atr_breve.group(2)
    if atr_frag and atr_clase_raw:
        aname, atipo = _parsear_atributo_frase(atr_frag)
        clase_dest = _resolver_nombre_clase(atr_clase_raw, clases_existentes)
        acciones.append(
            AccionPlanificada(
                tipo="agregar_atributo",
                explicacion=f"Agregar atributo {aname}: {atipo} a «{clase_dest}»",
                datos={"clase": clase_dest, "nombre": aname, "tipo": atipo, "visibilidad": "-"},
            )
        )

    # 5. Agregar método a clase (ambos órdenes: «agrega método X a Clase» y «agrega a Clase el método X»)
    m_met = re.search(
        r"(?:agrega|agregar|añade|añadir)\s+(?:el\s+|un\s+)?m[eé]todo\s+([A-Za-z0-9_]+)"
        r"(?:\s*\(([^)]*)\))?(?:\s*(?::|(?:que\s+)?(?:retorna|devuelve)\s+)\s*([A-Za-z0-9_]+))?"
        r"\s+(?:a|en|de)\s+(?:la\s+clase\s+)?([A-Za-z0-9_]+)"
        r"(?:\s+(?:que\s+)?(?:retorna|devuelve)\s+([A-Za-z0-9_]+))?",
        texto,
        re.I,
    )
    mname, raw_params, mret_raw, met_clase_raw = ("", "", "", "")
    if m_met:
        mname = m_met.group(1)
        raw_params = m_met.group(2) or ""
        mret_raw = m_met.group(3) or m_met.group(5) or "void"
        met_clase_raw = m_met.group(4)
    else:
        m_met_inv = re.search(
            r"(?:agrega|agregar|añade|añadir)\s+(?:a|en)\s+(?:la\s+clase\s+)?([A-Za-z0-9_]+)\s+"
            r"(?:el\s+|un\s+)?m[eé]todo\s+([A-Za-z0-9_]+)"
            r"(?:\s*\(([^)]*)\))?(?:\s*(?::|(?:que\s+)?(?:retorna|devuelve)\s+)\s*([A-Za-z0-9_]+))?",
            texto,
            re.I,
        )
        if m_met_inv:
            met_clase_raw = m_met_inv.group(1)
            mname = m_met_inv.group(2)
            raw_params = m_met_inv.group(3) or ""
            mret_raw = m_met_inv.group(4) or "void"
    if mname and met_clase_raw:
        parametros = []
        for frag in raw_params.split(","):
            if frag.strip():
                nombre, tipo = _parsear_atributo_frase(frag)
                parametros.append({"nombre": nombre, "tipo": tipo})
        mret = _normalizar_tipo_dato(mret_raw)
        clase_dest = _resolver_nombre_clase(met_clase_raw, clases_existentes)
        firma = ", ".join(f"{p['nombre']}: {p['tipo']}" for p in parametros)
        acciones.append(
            AccionPlanificada(
                tipo="agregar_metodo",
                explicacion=f"Agregar método +{mname}({firma}): {mret} a «{clase_dest}»",
                datos={"clase": clase_dest, "nombre": mname, "tipo_retorno": mret,
                       "visibilidad": "+", "parametros": parametros},
            )
        )

    m_borrar_miembro = re.search(
        r"(?:elimina|eliminar|borra|borrar|quita|quitar)\s+(?:el\s+)?(atributo|m[eé]todo)\s+"
        r"(.+?)(?:\(\))?\s+(?:de|en|a)\s+(?:la\s+clase\s+)?([A-Za-z0-9_]+)\s*(?:[.;!?]|$)",
        texto, re.I,
    )
    if m_borrar_miembro:
        miembro = "atributo" if m_borrar_miembro.group(1).lower() == "atributo" else "metodo"
        nombre, _ = _parsear_atributo_frase(m_borrar_miembro.group(2))
        clase = _resolver_nombre_clase(m_borrar_miembro.group(3), clases_existentes)
        acciones.append(AccionPlanificada(
            tipo=f"eliminar_{miembro}", explicacion=f"Eliminar {miembro} {nombre} de «{clase}»",
            datos={"clase": clase, "nombre": nombre},
        ))

    # 6. Herencia («A hereda de B», «que herede de B», «A es subclase de B»)
    m_her = re.search(
        r"(?:([A-Za-z0-9_]+)\s+)?(?:que\s+herede\s+de|hered[ae]\s+de|extiende(?:\s+a)?|es\s+subclase\s+de)\s+(?:la\s+clase\s+)?([A-Za-z0-9_]+)",
        texto,
        re.I,
    )
    if m_her:
        hijo = m_her.group(1)
        if not hijo or hijo.lower() in {"y", "clase", "una", "la", "haz", "que"}:
            hijo = acciones[0].datos.get("nombre") if acciones and acciones[0].tipo == "crear_clase" else ""
        padre = _resolver_nombre_clase(m_her.group(2), clases_existentes)
        if hijo and padre and hijo.lower() != padre.lower():
            acciones.append(
                AccionPlanificada(
                    tipo="crear_relacion",
                    explicacion=f"Herencia: «{_pascal_case(hijo)}» extiende a «{padre}»",
                    datos={
                        "origen": _resolver_nombre_clase(hijo, clases_existentes),
                        "destino": padre,
                        "tipo_relacion": "herencia",
                    },
                )
            )

    # 7. Frase natural «A tiene muchos/varios B» o «A se compone de B»
    m_tiene = re.search(
        r"(?:un\s+|una\s+|el\s+|la\s+)?([A-Za-z0-9_]+)\s+"
        r"(tiene|se\s+compone\s+de|contiene|se\s+agrega\s+a)\s+"
        r"(?:(much[oa]s|vari[oa]s|al\s+menos\s+un[oa]?|un[oa]?)\s+)?([A-Za-z0-9_]+)",
        texto,
        re.I,
    )
    if m_tiene and (m_tiene.group(3) or "compone" in m_tiene.group(2).lower() or "agrega" in m_tiene.group(2).lower()):
        orig = _resolver_nombre_clase(m_tiene.group(1), clases_existentes)
        verbo = m_tiene.group(2).lower()
        cuantificador = (m_tiene.group(3) or "").lower()
        dest_raw = m_tiene.group(4)
        dest = _resolver_nombre_clase(dest_raw, clases_existentes, plural=True)
        tipo_r = "composicion" if "compone" in verbo else ("agregacion" if "agrega" in verbo else "asociacion")
        multiplicidad = "1" if cuantificador in {"un", "una", "uno"} else (
            "1..*" if cuantificador.startswith("al menos") else "0..*"
        )
        acciones.append(
            AccionPlanificada(
                tipo="crear_relacion",
                explicacion=f"Relación {tipo_r} 1 a {multiplicidad} entre «{orig}» y «{dest}»",
                datos={
                    "origen": orig,
                    "destino": dest,
                    "tipo_relacion": tipo_r,
                    "multiplicidad_origen": "1",
                    "multiplicidad_destino": multiplicidad,
                },
            )
        )

    m_real = re.search(
        r"([A-Za-z0-9_]+)\s+(?:implementa|realiza)\s+(?:la\s+interfaz\s+)?([A-Za-z0-9_]+)",
        texto,
        re.I,
    )
    if m_real:
        acciones.append(
            AccionPlanificada(
                tipo="crear_relacion",
                explicacion=f"Realización: «{_pascal_case(m_real.group(1))}» implementa «{_pascal_case(m_real.group(2))}»",
                datos={
                    "origen": _pascal_case(m_real.group(1)),
                    "destino": _pascal_case(m_real.group(2)),
                    "tipo_relacion": "realizacion",
                },
            )
        )

    m_dep = re.search(r"\b([A-Za-z0-9_]+)\s+depend[ea]\s+de\s+(?:la\s+clase\s+)?([A-Za-z0-9_]+)\b", texto, re.I)
    if m_dep:
        origen = _resolver_nombre_clase(m_dep.group(1), clases_existentes)
        destino = _resolver_nombre_clase(m_dep.group(2), clases_existentes)
        acciones.append(AccionPlanificada(
            tipo="crear_relacion", explicacion=f"Dependencia: {origen} depende de {destino}",
            datos={"origen": origen, "destino": destino, "tipo_relacion": "dependencia"},
        ))

    # 8. Relacionar A con B (asociación/agregación/composición/dependencia/dirigida + multiplicidad)
    m_rel = re.search(
        r"(?:relaci[oó]na(?:r|la)?|asocia(?:r)?)\s+(?:([A-Za-z0-9_]+)\s+)?(?:con|y)\s+([A-Za-z0-9_]+)"
        r"(?:\s+(?:por\s+|como\s+|con\s+)?(composici[oó]n|agregaci[oó]n|dependencia|dirigida|asociaci[oó]n|herencia|realizaci[oó]n))?"
        r"(?:\s+(?:de\s+)?(?:([0-9*\.]+)\s+a\s+([0-9*\.]+)|(muchos\s+a\s+muchos)))?",
        texto,
        re.I,
    )
    if m_rel:
        origen = m_rel.group(1) or (acciones[0].datos.get("nombre") if acciones and acciones[0].tipo == "crear_clase" else "")
        destino = m_rel.group(2)
        raw_rel = (m_rel.group(3) or "asociacion").lower()
        tipo_rel = (
            "composicion"
            if "compos" in raw_rel
            else (
                "agregacion"
                if "agreg" in raw_rel
                else (
                    "dependencia"
                    if "depend" in raw_rel
                    else (
                        "dirigida"
                        if "dirig" in raw_rel
                        else (
                            "herencia"
                            if "heren" in raw_rel
                            else ("realizacion" if "realiz" in raw_rel else "asociacion")
                        )
                    )
                )
            )
        )
        m_orig = "0..*" if m_rel.group(6) else (m_rel.group(4) or "1")
        m_dest = "0..*" if m_rel.group(6) else (m_rel.group(5) or "0..*")
        if origen and destino:
            acciones.append(
                AccionPlanificada(
                    tipo="crear_relacion",
                    explicacion=f"Relación {tipo_rel} entre «{_pascal_case(origen)}» ({m_orig}) y «{_pascal_case(destino)}» ({m_dest})",
                    datos={
                        "origen": _pascal_case(origen),
                        "destino": _pascal_case(destino),
                        "tipo_relacion": tipo_rel,
                        "multiplicidad_origen": m_orig,
                        "multiplicidad_destino": m_dest,
                    },
                )
            )

    # 9. Agregar nota
    m_nota = re.search(r"(?:agrega|crea|añade)\s+(?:una\s+)?nota\s*[:«\"]?\s*(.+)", texto, re.I)
    if m_nota and not acciones:
        acciones.append(
            AccionPlanificada(
                tipo="agregar_nota",
                explicacion="Agregar nota UML al lienzo",
                datos={"texto": m_nota.group(1).strip(" \"»")},
            )
        )

    return acciones


def explicar_tema_tutor(mensaje: str, validacion: dict) -> str | None:
    """Respuestas pedagógicas propias del producto, aun sin RAG ni modelo externo."""
    consulta = _sin_tildes(mensaje).lower()
    if "qa" in consulta or "aviso" in consulta or "corregir" in consulta:
        hallazgos = validacion.get("hallazgos") or []
        if hallazgos:
            def relevancia(hallazgo):
                tokens = set(re.findall(r"\w+", _sin_tildes(hallazgo.get("mensaje", "")).lower()))
                return len(tokens.intersection(re.findall(r"\w+", consulta)))

            elegido = max(hallazgos, key=relevancia)
            return (
                f"El validador detectó: {elegido.get('mensaje', 'una observación del modelo')}.\n"
                f"Cómo corregirlo: {elegido.get('sugerencia') or 'Revisa el elemento indicado en la pestaña QA.'}\n"
                "Después vuelve a ejecutar la validación para comprobar el resultado."
            )
        return "No hay observaciones QA registradas. Valida el lienzo y selecciona el aviso que quieras revisar."
    if any(t in consulta for t in ("composicion", "agregacion", "asociacion")):
        return (
            "**Asociación:** dos clases se vinculan sin depender de su ciclo de vida. Ejemplo: Cliente y Pedido.\n"
            "**Agregación (rombo vacío):** un todo contiene partes que pueden existir por separado. Ejemplo: Equipo y Jugador.\n"
            "**Composición (rombo lleno):** las partes pertenecen al todo y su ciclo de vida depende de él. Ejemplo: Pedido y DetallePedido.\n"
            "En el lienzo elige la relación, conecta el todo con la parte y define sus multiplicidades, por ejemplo 1 a 0..*."
        )
    if "herencia" in consulta or "realizacion" in consulta or "interfaz" in consulta:
        return (
            "**Herencia:** la subclase especializa a una clase base, por ejemplo Médico hereda de Persona. "
            "La flecha triangular vacía apunta a Persona.\n"
            "**Realización:** una clase implementa el contrato de una interfaz, por ejemplo PagoTarjeta implementa MedioPago. "
            "Se representa mediante línea discontinua con triángulo vacío hacia la interfaz."
        )
    if "multiplicidad" in consulta or "cardinalidad" in consulta:
        return "La multiplicidad indica cuántas instancias pueden vincularse: 1 exactamente una, 0..1 opcional, 0..* ninguna o varias, 1..* al menos una. Ejemplo: un Cliente puede tener 0..* pedidos; cada Pedido pertenece a 1 Cliente."
    if any(t in consulta for t in ("regla de negocio", "reglas de negocio", "metodo", "metodos")):
        return (
            "Un método describe una operación de la clase, con parámetros y retorno. Ejemplo: Pedido.confirmar(): void.\n"
            "En su especificación, define el objetivo, reglas verificables (rango, longitud, obligatorio, transición), "
            "precondiciones (p. ej. estado == BORRADOR) y postcondiciones (p. ej. estado = CONFIRMADO). "
            "El generador compila las reglas declarativas a validaciones reales en el Service de Spring Boot (HTTP 409) "
            "y deja la prosa libre documentada como comentario para completar en Java."
        )
    if "atributo" in consulta or "clave primaria" in consulta:
        return "Un atributo guarda un dato de una clase, con nombre, tipo y visibilidad. Ejemplo: Cliente tiene id: UUID como clave primaria y nombre: String. Puedes agregarlo desde el panel de la clase o pedir «Agrega atributo dirección de tipo String a Cliente»."
    return None
