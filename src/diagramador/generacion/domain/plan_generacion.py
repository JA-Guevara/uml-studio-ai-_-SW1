"""Constructor del PlanGeneracion inmutable y coordinado (Backend Spring Boot ↔ Flutter)."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata

from diagramador.generacion.domain.contratos import (
    AtributoPlan,
    DiagnosticoPreflight,
    EntidadPlan,
    EnumPlan,
    InterfazPlan,
    MetodoPlan,
    OpcionesGeneracion,
    PlanGeneracion,
    RelacionJPAPlan,
)
from diagramador.generacion.domain.reglas_backend import (
    a_identificador_java,
    a_snake_case,
    compilar_reglas_metodo_java,
    es_multiplicidad_multiple,
    es_palabra_reservada_java,
    pluralizar_recurso,
    tipo_java_para,
    validaciones_jakarta,
    valor_ejemplo_para,
)
from diagramador.generacion.domain.reglas_movil import (
    construir_gramatica_voz_espanol,
    tipo_dart_y_sqlite,
)
from diagramador.generacion.domain.tema_flutter import (
    TemaFlutterV2,
    auditar_accesibilidad_tema,
    normalizar_tema_flutter,
)


_RESERVADAS_DART = frozenset({
    "abstract", "as", "assert", "async", "await", "base", "break", "case", "catch", "class",
    "const", "continue", "covariant", "default", "deferred", "do", "dynamic", "else", "enum",
    "export", "extends", "extension", "external", "factory", "false", "final", "finally", "for",
    "function", "get", "hide", "if", "implements", "import", "in", "interface", "is", "late",
    "library", "mixin", "new", "null", "on", "operator", "part", "required", "rethrow", "return",
    "sealed", "set", "show", "static", "super", "switch", "sync", "this", "throw", "true", "try",
    "typedef", "var", "void", "when", "while", "with", "yield", "flutter", "test", "dart",
})


def opciones_desde_titulo(titulo: str, slug: str) -> OpcionesGeneracion:
    """Deriva artefacto Maven, paquete Java y paquete Flutter válidos desde el título del diagrama."""
    fuente = (titulo or "").strip() or (slug or "").strip()
    sin_acentos = "".join(
        ch for ch in unicodedata.normalize("NFKD", fuente) if not unicodedata.combining(ch)
    ).lower()
    artefacto = re.sub(r"[^a-z0-9]+", "-", sin_acentos).strip("-")[:40].strip("-")
    if not artefacto or not artefacto[0].isalpha():
        artefacto = f"app-{artefacto}" if artefacto else "backend-uml"

    paquete_snake = re.sub(r"[^a-z0-9]+", "_", sin_acentos).strip("_")[:40].strip("_")
    if not paquete_snake or not paquete_snake[0].isalpha():
        paquete_snake = f"app_{paquete_snake}" if paquete_snake else "app_uml_generada"
    if len(paquete_snake) < 3 or paquete_snake in _RESERVADAS_DART or es_palabra_reservada_java(paquete_snake):
        paquete_snake = f"app_{paquete_snake}"

    subpaquete_java = paquete_snake
    if es_palabra_reservada_java(subpaquete_java):
        subpaquete_java = f"app_{subpaquete_java}"

    return OpcionesGeneracion(
        paquete_java=f"com.diagramador.{subpaquete_java}",
        nombre_artefacto=artefacto,
        nombre_paquete_flutter=paquete_snake,
    )


_opciones_desde_titulo = opciones_desde_titulo


def construir_plan_generacion(
    modelo: dict,
    *,
    titulo: str,
    slug: str,
    opciones: OpcionesGeneracion | None = None,
    tema_raw: dict | None = None,
) -> PlanGeneracion:
    opts = opciones or _opciones_desde_titulo(titulo, slug)
    tema: TemaFlutterV2 = normalizar_tema_flutter(tema_raw, titulo_diagrama=titulo)
    wcag = auditar_accesibilidad_tema(tema)

    clases_raw = modelo.get("clases") or []
    relaciones_raw = modelo.get("relaciones") or []
    diagnosticos: list[DiagnosticoPreflight] = []

    if not clases_raw:
        diagnosticos.append(
            DiagnosticoPreflight(
                severidad="error",
                codigo="SIN_CLASES",
                mensaje="El diagrama no contiene clases para generar código.",
            )
        )

    # 1. Clasificar enumeraciones, interfaces y clases/abstractas
    enums: list[EnumPlan] = []
    interfaces: list[InterfazPlan] = []
    mapa_enum_valores: dict[str, tuple[str, ...]] = {}
    id_a_nombre: dict[str, str] = {}
    id_a_tipo: dict[str, str] = {}
    id_a_raw: dict[str, dict] = {}

    for c in clases_raw:
        cid = str(c.get("id") or "")
        nombre_java = a_identificador_java(c.get("nombre") or "Entidad", pascal=True)
        tipo_el = (c.get("tipo_elemento") or "clase").lower()
        id_a_nombre[cid] = nombre_java
        id_a_tipo[cid] = tipo_el
        id_a_raw[cid] = c

        if tipo_el == "enumeracion":
            vals = tuple(
                a_identificador_java(v, pascal=False).upper()
                for v in (c.get("valores_enum") or ["ACTIVO", "INACTIVO"])
                if str(v).strip()
            ) or ("ACTIVO", "INACTIVO")
            enums.append(EnumPlan(nombre=nombre_java, valores=vals))
            mapa_enum_valores[nombre_java] = vals

    nombres_enums = set(mapa_enum_valores.keys())

    def _construir_metodos(
        metodos_raw: list[dict],
        ruta_entidad: str,
        atributos_entidad: list[AtributoPlan] | None = None,
    ) -> tuple[MetodoPlan, ...]:
        salida: list[MetodoPlan] = []
        atributos_por_camel = {
            a.nombre_camel: (a.tipo_java, a.es_enum)
            for a in (atributos_entidad or [])
        }
        for m in metodos_raw:
            m_nombre = a_identificador_java(m.get("nombre") or "ejecutar", pascal=False)
            ret_java, ret_enum = tipo_java_para(m.get("tipo_retorno") or "void", nombres_enums)
            ret_dart, _, _ = tipo_dart_y_sqlite(ret_java, ret_enum)
            params: list[tuple[str, str, str]] = []
            params_java: dict[str, str] = {}
            for p in m.get("parametros") or []:
                p_nom = a_identificador_java(p.get("nombre") or "arg", pascal=False)
                p_java, p_enum = tipo_java_para(p.get("tipo") or "String", nombres_enums, p_nom)
                p_dart, _, _ = tipo_dart_y_sqlite(p_java, p_enum)
                params.append((p_nom, p_java, p_dart))
                params_java[p_nom] = p_java
            spec = m.get("especificacion") or {}
            ruta_spec = (spec.get("ruta") or "").strip()
            if not ruta_spec and spec.get("descripcion_funcional"):
                ruta_spec = f"{ruta_entidad}/{{id}}/{a_snake_case(m_nombre)}"
            reglas_java, enums_reglas = (
                compilar_reglas_metodo_java(
                    reglas_negocio=spec.get("reglas_negocio") or [],
                    precondiciones=spec.get("precondiciones") or [],
                    postcondiciones=spec.get("postcondiciones") or [],
                    atributos_por_camel=atributos_por_camel,
                    parametros_por_nombre=params_java,
                    enum_valores=mapa_enum_valores,
                )
                if atributos_entidad is not None and spec.get("descripcion_funcional")
                else ((), ())
            )
            salida.append(
                MetodoPlan(
                    nombre=m_nombre,
                    tipo_retorno_java=ret_java,
                    tipo_retorno_dart=ret_dart,
                    parametros=tuple(params),
                    descripcion_funcional=(spec.get("descripcion_funcional") or "").strip(),
                    tipo_operacion=(spec.get("tipo_operacion") or "business_action").strip(),
                    exposicion=(spec.get("exposicion") or "user_action").strip(),
                    metodo_http=(spec.get("metodo_http") or "POST").upper(),
                    ruta=ruta_spec,
                    precondiciones=tuple(spec.get("precondiciones") or []),
                    postcondiciones=tuple(spec.get("postcondiciones") or []),
                    reglas_java=reglas_java,
                    enums_reglas=enums_reglas,
                )
            )
        return tuple(salida)

    for c in clases_raw:
        if (c.get("tipo_elemento") or "").lower() == "interfaz":
            nombre_java = id_a_nombre[str(c.get("id"))]
            interfaces.append(
                InterfazPlan(
                    nombre=nombre_java,
                    metodos=_construir_metodos(c.get("metodos") or [], ""),
                )
            )

    # 2. Resolver herencia y detectar ciclos
    superclase_de: dict[str, str] = {}
    hijos_de: dict[str, list[str]] = {}
    interfaces_de: dict[str, list[str]] = {}

    for r in relaciones_raw:
        orig = str(r.get("origen_id") or "")
        dest = str(r.get("destino_id") or "")
        if orig not in id_a_nombre or dest not in id_a_nombre or orig == dest:
            continue
        tipo_r = (r.get("tipo") or "asociacion").lower()
        if tipo_r == "herencia":
            superclase_de[orig] = dest
            hijos_de.setdefault(dest, []).append(orig)
        elif tipo_r == "realizacion":
            interfaces_de.setdefault(orig, []).append(id_a_nombre[dest])

    for cid in list(superclase_de.keys()):
        visitados = {cid}
        actual = superclase_de.get(cid)
        while actual:
            if actual in visitados:
                diagnosticos.append(
                    DiagnosticoPreflight(
                        severidad="error",
                        codigo="HERENCIA_CICLICA",
                        mensaje=f"Ciclo de herencia detectado involucrando a «{id_a_nombre[cid]}».",
                    )
                )
                break
            visitados.add(actual)
            actual = superclase_de.get(actual)

    def _raiz_herencia(cid: str) -> str:
        visitados: set[str] = set()
        actual = cid
        while actual in superclase_de and actual not in visitados:
            visitados.add(actual)
            actual = superclase_de[actual]
        return actual

    # 3. Pre-resolver atributos propios y tipo/nombre exacto de PK por clase (incluyendo herencia)
    atributos_propios_por_id: dict[str, list[AtributoPlan]] = {}
    pk_info_por_id: dict[str, tuple[str, str, str]] = {}  # (tipo_pk_java, nombre_pk, nombre_pk_snake)

    for c in clases_raw:
        tipo_el = (c.get("tipo_elemento") or "clase").lower()
        if tipo_el not in {"clase", "abstracta"}:
            continue
        cid = str(c.get("id"))
        sup_id = superclase_de.get(cid)
        nombre_java = id_a_nombre[cid]
        atributos_plan: list[AtributoPlan] = []
        tiene_pk = False
        tipo_pk = "Long"
        nombre_pk = "id"
        nombres_usados: set[str] = set()

        for atr in c.get("atributos") or []:
            raw_atr = (atr.get("nombre") or "campo").strip()
            if es_palabra_reservada_java(raw_atr):
                diagnosticos.append(
                    DiagnosticoPreflight(
                        severidad="advertencia",
                        codigo="PALABRA_RESERVADA_JAVA",
                        mensaje=f"El atributo «{raw_atr}» en «{nombre_java}» es palabra reservada de Java; se renombró automáticamente a «{a_identificador_java(raw_atr, pascal=False)}».",
                    )
                )
            camel = a_identificador_java(raw_atr, pascal=False)
            if camel.lower() in {"syncid", "updatedat", "deleted"}:
                camel = f"{camel}Campo"
            if camel.lower() in nombres_usados:
                continue
            nombres_usados.add(camel.lower())
            tipo_j, es_en = tipo_java_para(atr.get("tipo") or "String", nombres_enums, camel)
            tipo_d, tipo_sql, def_dart = tipo_dart_y_sqlite(tipo_j, es_en)
            es_candidato_pk = bool(atr.get("es_clave_primaria")) or camel.lower() == "id"
            if sup_id and es_candidato_pk:
                # Las subclases heredan @Id de la superclase en InheritanceType.JOINED
                continue
            es_pk = es_candidato_pk and not tiene_pk
            if es_pk:
                tiene_pk = True
                tipo_pk = tipo_j if tipo_j in {"UUID", "String", "Integer", "Long"} else "Long"
                nombre_pk = camel
                tipo_j = tipo_pk
            es_nulo = False if bool(atr.get("requerido")) else bool(atr.get("es_nulo"))
            val_sql, val_json = valor_ejemplo_para(camel, tipo_j, es_en, mapa_enum_valores)
            atributos_plan.append(
                AtributoPlan(
                    nombre=atr.get("nombre") or camel,
                    nombre_camel=camel,
                    nombre_snake=a_snake_case(camel),
                    tipo_uml=atr.get("tipo") or "String",
                    tipo_java=tipo_j,
                    tipo_dart=tipo_d,
                    tipo_sqlite=tipo_sql,
                    es_clave_primaria=es_pk,
                    es_nulo=es_nulo,
                    es_enum=es_en,
                    validaciones_java=validaciones_jakarta(camel, tipo_j, es_nulo, es_pk),
                    ejemplo_sql=val_sql,
                    ejemplo_json=val_json,
                    valor_dart_defecto=def_dart,
                )
            )

        if not tiene_pk and not sup_id:
            diagnosticos.append(
                DiagnosticoPreflight(
                    severidad="advertencia",
                    codigo="PK_AUTOINYECTADA",
                    mensaje=f"Se añadió `id: Long` (@Id) automáticamente a «{nombre_java}» para que JPA compile.",
                )
            )
            atributos_plan.insert(
                0,
                AtributoPlan(
                    nombre="id",
                    nombre_camel="id",
                    nombre_snake="id",
                    tipo_uml="Long",
                    tipo_java="Long",
                    tipo_dart="int",
                    tipo_sqlite="INTEGER",
                    es_clave_primaria=True,
                    es_nulo=False,
                    es_enum=False,
                    ejemplo_sql="1",
                    ejemplo_json=1,
                    valor_dart_defecto="0",
                ),
            )
            tipo_pk = "Long"
            nombre_pk = "id"

        atributos_propios_por_id[cid] = atributos_plan
        if not sup_id:
            pk_info_por_id[cid] = (tipo_pk, nombre_pk, a_snake_case(nombre_pk))

    # Propagar tipo/nombre de PK desde la raíz de herencia a todas las subclases
    for cid in atributos_propios_por_id:
        if cid not in pk_info_por_id:
            raiz = _raiz_herencia(cid)
            pk_info_por_id[cid] = pk_info_por_id.get(raiz, ("Long", "id", "id"))

    def _pk_de(cid: str) -> tuple[str, str]:
        info = pk_info_por_id.get(cid, ("Long", "id", "id"))
        return info[0], info[1]

    # 4. Resolver relaciones JPA con el tipo real de PK del destino (UUID / Long / Integer / String)
    relaciones_por_clase: dict[str, list[RelacionJPAPlan]] = {cid: [] for cid in id_a_nombre}

    for r in relaciones_raw:
        orig = str(r.get("origen_id") or "")
        dest = str(r.get("destino_id") or "")
        if orig not in id_a_nombre or dest not in id_a_nombre or orig == dest:
            continue
        tipo_r = (r.get("tipo") or "asociacion").lower()
        if tipo_r not in {"asociacion", "dirigida", "agregacion", "composicion"}:
            continue
        # Ignorar relaciones apuntando a enumeraciones o interfaces (no son @Entity)
        if id_a_tipo.get(orig) not in {"clase", "abstracta"} or id_a_tipo.get(dest) not in {"clase", "abstracta"}:
            continue

        asoc_cls_id = str(r.get("clase_asociativa_id") or "")
        if asoc_cls_id and asoc_cls_id in atributos_propios_por_id:
            nom_orig, nom_dest = id_a_nombre[orig], id_a_nombre[dest]
            pk_o_t, pk_o_n = _pk_de(orig)
            pk_d_t, pk_d_n = _pk_de(dest)
            relaciones_por_clase[asoc_cls_id].append(
                RelacionJPAPlan(
                    cardinalidad="ManyToOne",
                    tipo_uml="asociacion",
                    campo_java=a_identificador_java(nom_orig, pascal=False),
                    campo_snake=a_snake_case(nom_orig),
                    clase_destino=nom_orig,
                    tipo_pk_destino=pk_o_t,
                    nombre_pk_destino=pk_o_n,
                    columna_fk=f"{a_snake_case(nom_orig)}_id",
                    es_dueno_fk=True,
                )
            )
            relaciones_por_clase[asoc_cls_id].append(
                RelacionJPAPlan(
                    cardinalidad="ManyToOne",
                    tipo_uml="asociacion",
                    campo_java=a_identificador_java(nom_dest, pascal=False),
                    campo_snake=a_snake_case(nom_dest),
                    clase_destino=nom_dest,
                    tipo_pk_destino=pk_d_t,
                    nombre_pk_destino=pk_d_n,
                    columna_fk=f"{a_snake_case(nom_dest)}_id",
                    es_dueno_fk=True,
                )
            )
            continue

        orig_muchos = es_multiplicidad_multiple(r.get("multiplicidad_origen"))
        dest_muchos = es_multiplicidad_multiple(r.get("multiplicidad_destino"))
        nom_orig, nom_dest = id_a_nombre[orig], id_a_nombre[dest]
        pk_o_t, pk_o_n = _pk_de(orig)
        pk_d_t, pk_d_n = _pk_de(dest)
        es_comp = tipo_r == "composicion"

        if not orig_muchos and dest_muchos:
            campo_fk_en_dest = a_identificador_java(r.get("rol_origen") or nom_orig, pascal=False)
            campo_col_java = a_identificador_java(
                pluralizar_recurso(a_snake_case(r.get("rol_destino") or nom_dest)),
                pascal=False,
            )
            relaciones_por_clase[orig].append(
                RelacionJPAPlan(
                    cardinalidad="OneToMany",
                    tipo_uml=tipo_r,
                    campo_java=campo_col_java,
                    campo_snake=a_snake_case(campo_col_java),
                    clase_destino=nom_dest,
                    tipo_pk_destino=pk_d_t,
                    nombre_pk_destino=pk_d_n,
                    mapped_by=campo_fk_en_dest,
                    es_composicion=es_comp,
                )
            )
            relaciones_por_clase[dest].append(
                RelacionJPAPlan(
                    cardinalidad="ManyToOne",
                    tipo_uml=tipo_r,
                    campo_java=campo_fk_en_dest,
                    campo_snake=a_snake_case(campo_fk_en_dest),
                    clase_destino=nom_orig,
                    tipo_pk_destino=pk_o_t,
                    nombre_pk_destino=pk_o_n,
                    columna_fk=f"{a_snake_case(campo_fk_en_dest)}_id",
                    es_composicion=es_comp,
                    es_dueno_fk=True,
                )
            )
        elif orig_muchos and not dest_muchos:
            campo_fk_en_orig = a_identificador_java(r.get("rol_destino") or nom_dest, pascal=False)
            relaciones_por_clase[orig].append(
                RelacionJPAPlan(
                    cardinalidad="ManyToOne",
                    tipo_uml=tipo_r,
                    campo_java=campo_fk_en_orig,
                    campo_snake=a_snake_case(campo_fk_en_orig),
                    clase_destino=nom_dest,
                    tipo_pk_destino=pk_d_t,
                    nombre_pk_destino=pk_d_n,
                    columna_fk=f"{a_snake_case(campo_fk_en_orig)}_id",
                    es_composicion=es_comp,
                    es_dueno_fk=True,
                )
            )
        elif orig_muchos and dest_muchos:
            campo_col = a_identificador_java(pluralizar_recurso(a_snake_case(nom_dest)), pascal=False)
            relaciones_por_clase[orig].append(
                RelacionJPAPlan(
                    cardinalidad="ManyToMany",
                    tipo_uml=tipo_r,
                    campo_java=campo_col,
                    campo_snake=a_snake_case(campo_col),
                    clase_destino=nom_dest,
                    tipo_pk_destino=pk_d_t,
                    nombre_pk_destino=pk_d_n,
                    tabla_union=f"{a_snake_case(nom_orig)}_{a_snake_case(nom_dest)}",
                    es_dueno_fk=True,
                )
            )
        else:
            campo_uno = a_identificador_java(r.get("rol_destino") or nom_dest, pascal=False)
            relaciones_por_clase[orig].append(
                RelacionJPAPlan(
                    cardinalidad="OneToOne",
                    tipo_uml=tipo_r,
                    campo_java=campo_uno,
                    campo_snake=a_snake_case(campo_uno),
                    clase_destino=nom_dest,
                    tipo_pk_destino=pk_d_t,
                    nombre_pk_destino=pk_d_n,
                    columna_fk=f"{a_snake_case(campo_uno)}_id",
                    es_composicion=es_comp,
                    es_dueno_fk=True,
                )
            )

    def _cadena_ancestros(cid: str) -> list[str]:
        cadena: list[str] = []
        visitados: set[str] = {cid}
        actual = superclase_de.get(cid)
        while actual and actual not in visitados:
            cadena.insert(0, actual)
            visitados.add(actual)
            actual = superclase_de.get(actual)
        return cadena

    # 5. Construir EntidadPlan completo (con campos heredados en DTO y repositorios FK deduplicados)
    entidades: list[EntidadPlan] = []
    tiene_entidad_auth = False

    for idx_ent, c in enumerate(clases_raw, start=1):
        tipo_el = (c.get("tipo_elemento") or "clase").lower()
        if tipo_el not in {"clase", "abstracta"}:
            continue
        cid = str(c.get("id"))
        nombre_java = id_a_nombre[cid]
        snake = a_snake_case(nombre_java)
        plural = pluralizar_recurso(snake)
        ruta_api = f"/api/{plural}"
        sup_id = superclase_de.get(cid)
        sup_nombre = id_a_nombre[sup_id] if sup_id else None

        atributos_plan = atributos_propios_por_id[cid]
        tipo_pk, nombre_pk, nombre_pk_snake = pk_info_por_id[cid]

        # Recolectar atributos de ancestros + propios para el DTO de clases concretas
        dto_campos: list[AtributoPlan] = []
        vistos_dto_low: set[str] = {nombre_pk.lower()}
        for anc_id in _cadena_ancestros(cid):
            for atr in atributos_propios_por_id.get(anc_id, []):
                if not atr.es_clave_primaria and atr.nombre_camel.lower() not in vistos_dto_low:
                    vistos_dto_low.add(atr.nombre_camel.lower())
                    dto_campos.append(atr)
        propios_no_pk = [a for a in atributos_plan if not a.es_clave_primaria]
        for atr in propios_no_pk:
            if atr.nombre_camel.lower() not in vistos_dto_low:
                vistos_dto_low.add(atr.nombre_camel.lower())
                dto_campos.append(atr)

        # Deduplicar relaciones por campo_java (y evitar colisiones con atributos y FKs en DTO)
        nombres_atr_low = {a.nombre_camel.lower() for a in atributos_plan} | vistos_dto_low
        rels_unicas: list[RelacionJPAPlan] = []
        campos_rel_low: set[str] = set()
        for rel in relaciones_por_clase.get(cid, []):
            clave_rel = rel.campo_java.lower()
            fk_dto_low = f"{clave_rel}id" if rel.cardinalidad in {"ManyToOne", "OneToOne"} else f"{clave_rel}ids"
            if clave_rel in campos_rel_low or clave_rel in nombres_atr_low or fk_dto_low in nombres_atr_low:
                continue
            campos_rel_low.add(clave_rel)
            rels_unicas.append(rel)

        # Repositorios FK y ManyToMany únicos para inyectar en Service (sin duplicados ni autoreferencia)
        repos_fk: list[str] = []
        for rel in rels_unicas:
            if rel.cardinalidad in {"ManyToOne", "OneToOne", "ManyToMany"} and rel.clase_destino != nombre_java:
                if rel.clase_destino not in repos_fk:
                    repos_fk.append(rel.clase_destino)

        seed_pk_sql = ""
        if tipo_pk == "UUID":
            seed_pk_sql = f"'11111111-1111-4111-8111-0000000000{idx_ent:02d}'"
        elif tipo_pk == "String":
            seed_pk_sql = f"'seed-{snake}-1'"

        nombres_atr_low = {a.nombre_camel.lower() for a in dto_campos}
        if nombre_java.lower() in {"usuario", "user", "cuenta"} and (
            {"email", "password"} <= nombres_atr_low or {"correo", "contrasena"} <= nombres_atr_low
        ):
            tiene_entidad_auth = True

        metodos_plan = _construir_metodos(c.get("metodos") or [], ruta_api, dto_campos)
        enums_reglas_ent: list[str] = []
        for met in metodos_plan:
            for en in met.enums_reglas:
                if en not in enums_reglas_ent:
                    enums_reglas_ent.append(en)

        entidades.append(
            EntidadPlan(
                id=cid,
                nombre=nombre_java,
                nombre_snake=snake,
                nombre_plural=plural,
                ruta_api=ruta_api,
                es_abstracta=tipo_el == "abstracta",
                es_raiz_herencia=cid in hijos_de and sup_nombre is None,
                superclase=sup_nombre,
                interfaces=tuple(interfaces_de.get(cid, [])),
                atributos=tuple(atributos_plan),
                relaciones=tuple(rels_unicas),
                metodos=metodos_plan,
                tiene_pk_propia=sup_nombre is None,
                tipo_pk_java=tipo_pk,
                nombre_pk=nombre_pk,
                nombre_pk_snake=nombre_pk_snake,
                seed_pk_sql=seed_pk_sql,
                campos_propios_no_pk=tuple(propios_no_pk),
                campos_requeridos_dto=tuple(dto_campos),
                repositorios_fk=tuple(repos_fk),
                enums_reglas=tuple(enums_reglas_ent),
            )
        )

    if not wcag["aprobado_wcag_aa"]:
        for adv in wcag["advertencias"]:
            diagnosticos.append(
                DiagnosticoPreflight(severidad="advertencia", codigo="WCAG_CONTRASTE", mensaje=adv)
            )

    entidades_concretas = [e for e in entidades if not e.es_abstracta]
    comandos_voz = construir_gramatica_voz_espanol(
        [
            {
                "nombre": e.nombre,
                "nombre_snake": e.nombre_snake,
                "nombre_plural": e.nombre_plural,
                "ruta_api": e.ruta_api,
                "atributos": [
                    {"nombre_camel": a.nombre_camel, "es_clave_primaria": False}
                    for a in e.campos_requeridos_dto
                ],
            }
            for e in entidades_concretas
        ]
    )

    manifiesto_ui = {
        "nombre_app": tema.nombre_app,
        "tema": tema.model_dump(),
        "wcag": wcag,
        "entidades": [
            {
                "nombre": e.nombre,
                "ruta_api": e.ruta_api,
                "campos": [
                    {"nombre": a.nombre_camel, "tipo": a.tipo_dart, "ejemplo": a.ejemplo_json}
                    for a in e.campos_requeridos_dto
                ],
                "acciones_negocio": [
                    {
                        "nombre": m.nombre,
                        "descripcion": m.descripcion_funcional,
                        "metodo_http": m.metodo_http,
                        "ruta": m.ruta,
                    }
                    for m in e.metodos
                    if m.descripcion_funcional
                ],
            }
            for e in entidades_concretas
        ],
    }

    firma_obj = {
        "slug": slug,
        "entidades": [e.nombre for e in entidades],
        "enums": [e.nombre for e in enums],
        "tema": tema.model_dump(),
        "paquete": opts.paquete_java,
    }
    canonical_hash = hashlib.sha256(
        json.dumps(firma_obj, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()[:16]

    bloqueante = any(d.severidad == "error" for d in diagnosticos)
    return PlanGeneracion(
        titulo=titulo,
        slug=slug,
        canonical_hash=canonical_hash,
        opciones=opts,
        tema=tema,
        wcag=wcag,
        entidades=tuple(entidades),
        enumeraciones=tuple(enums),
        interfaces=tuple(interfaces),
        diagnosticos=tuple(diagnosticos),
        tiene_errores_bloqueantes=bloqueante,
        tiene_entidad_auth=tiene_entidad_auth,
        comandos_voz_es=tuple(comandos_voz),
        manifiesto_ui=manifiesto_ui,
    )
