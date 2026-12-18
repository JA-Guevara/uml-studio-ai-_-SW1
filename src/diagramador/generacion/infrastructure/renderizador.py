"""Renderizador Jinja2 para proyectos coordinados Spring Boot 3 + Flutter 3."""
from __future__ import annotations

import json
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from diagramador.generacion.domain.contratos import ArchivoGenerado, PlanGeneracion
from diagramador.generacion.domain.ddl_postgres import generar_ddl_postgresql
from diagramador.generacion.domain.tema_flutter import hex_a_dart_color

DIR_PLANTILLAS = Path(__file__).resolve().parent / "plantillas"


def _entorno(subcarpeta: str) -> Environment:
    entorno = Environment(
        loader=FileSystemLoader(str(DIR_PLANTILLAS / subcarpeta)),
        autoescape=False,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    # Un literal JSON de cadena es compatible con Dart salvo la interpolación `$`.
    entorno.filters["dart_literal"] = lambda valor: json.dumps(str(valor), ensure_ascii=True).replace("$", "\\$")
    return entorno


def _ordenar_semillas_y_fks(plan: PlanGeneracion) -> tuple[list[dict], list[dict], dict[str, str]]:
    """Ordena semillas raíz por dependencias FK y enlaza FKs con los UUID semilla disponibles."""
    por_nombre = {e.nombre: e for e in plan.entidades}
    seed_id_por_nombre: dict[str, str] = {}
    for e in plan.entidades:
        if not e.es_abstracta and e.seed_pk_sql:
            seed_id_por_nombre[e.nombre] = e.seed_pk_sql

    raices = [e for e in plan.entidades if not e.es_abstracta and not e.superclase]
    # Ordenamiento topológico simple para que el padre se inserte antes que el hijo FK
    ordenadas: list = []
    restantes = list(raices)
    insertadas: set[str] = set()
    for _ in range(len(raices) + 1):
        progreso = False
        siguiente_rest = []
        for e in restantes:
            deps = {
                r.clase_destino
                for r in e.relaciones
                if r.cardinalidad in {"ManyToOne", "OneToOne"}
                and r.clase_destino in por_nombre
                and r.clase_destino != e.nombre
                and not por_nombre[r.clase_destino].es_abstracta
                and not por_nombre[r.clase_destino].superclase
            }
            if deps <= insertadas:
                ordenadas.append(e)
                insertadas.add(e.nombre)
                progreso = True
            else:
                siguiente_rest.append(e)
        restantes = siguiente_rest
        if not progreso:
            ordenadas.extend(restantes)
            break

    ya_sembradas: set[str] = set()
    semillas_raiz: list[dict] = []
    for ent in ordenadas:
        cols: list[str] = []
        vals: list[str] = []
        if ent.seed_pk_sql:
            cols.append(ent.nombre_pk_snake)
            vals.append(ent.seed_pk_sql)
        for atr in ent.campos_propios_no_pk:
            cols.append(atr.nombre_snake)
            vals.append(atr.ejemplo_sql)
        for rel in ent.relaciones:
            if rel.cardinalidad in {"ManyToOne", "OneToOne"} and rel.clase_destino in ya_sembradas:
                fk_val = seed_id_por_nombre.get(rel.clase_destino)
                if fk_val and rel.columna_fk and rel.columna_fk not in cols:
                    cols.append(rel.columna_fk)
                    vals.append(fk_val)
        cols.extend(["sync_id", "updated_at", "deleted"])
        vals.extend([f"'seed-{ent.nombre_snake}-1'", "CURRENT_TIMESTAMP", "FALSE"])
        semillas_raiz.append(
            {"nombre": ent.nombre, "tabla": ent.nombre_snake, "columnas": cols, "valores": vals}
        )
        ya_sembradas.add(ent.nombre)

    semillas_sub: list[dict] = []
    for ent in plan.entidades:
        if ent.es_abstracta or not ent.superclase:
            continue
        padre = por_nombre.get(ent.superclase)
        if not padre or padre.superclase:
            continue
        p_cols: list[str] = []
        p_vals: list[str] = []
        if ent.seed_pk_sql:
            p_cols.append(ent.nombre_pk_snake)
            p_vals.append(ent.seed_pk_sql)
        for atr in padre.campos_propios_no_pk:
            p_cols.append(atr.nombre_snake)
            p_vals.append(atr.ejemplo_sql)
        p_cols.extend(["sync_id", "updated_at", "deleted"])
        p_vals.extend([f"'seed-{ent.nombre_snake}-1'", "CURRENT_TIMESTAMP", "FALSE"])

        h_cols = [ent.nombre_pk_snake]
        h_vals = [
            ent.seed_pk_sql if ent.seed_pk_sql else f"(SELECT MAX({ent.nombre_pk_snake}) FROM {padre.nombre_snake})"
        ]
        for atr in ent.campos_propios_no_pk:
            h_cols.append(atr.nombre_snake)
            h_vals.append(atr.ejemplo_sql)
        for rel in ent.relaciones:
            if rel.cardinalidad in {"ManyToOne", "OneToOne"} and rel.clase_destino in ya_sembradas:
                fk_val = seed_id_por_nombre.get(rel.clase_destino)
                if fk_val and rel.columna_fk and rel.columna_fk not in h_cols:
                    h_cols.append(rel.columna_fk)
                    h_vals.append(fk_val)

        semillas_sub.append(
            {
                "nombre": ent.nombre,
                "nombre_snake": ent.nombre_snake,
                "padre_tabla": padre.nombre_snake,
                "padre_columnas": p_cols,
                "padre_valores": p_vals,
                "hijo_columnas": h_cols,
                "hijo_valores": h_vals,
            }
        )
        ya_sembradas.add(ent.nombre)

    return semillas_raiz, semillas_sub, seed_id_por_nombre


def _payloads_ejemplo(plan: PlanGeneracion, seed_ids: dict[str, str] | None = None) -> dict[str, str]:
    seed_map = seed_ids or {}
    payloads: dict[str, str] = {}
    for ent in plan.entidades:
        obj: dict[str, object] = {atr.nombre_camel: atr.ejemplo_json for atr in ent.campos_requeridos_dto}
        for rel in ent.relaciones:
            if rel.cardinalidad in {"ManyToOne", "OneToOne"}:
                raw_seed = seed_map.get(rel.clase_destino, "").strip("'")
                if raw_seed:
                    obj[f"{rel.campo_java}Id"] = raw_seed
            elif rel.cardinalidad == "ManyToMany":
                raw_seed = seed_map.get(rel.clase_destino, "").strip("'")
                obj[f"{rel.campo_java}Ids"] = [raw_seed] if raw_seed else []
        payloads[ent.nombre] = json.dumps(obj, ensure_ascii=False, indent=2)
    return payloads


def renderizar_backend_springboot(plan: PlanGeneracion, prefijo: str = "") -> list[ArchivoGenerado]:
    env = _entorno("backend")
    paquete_ruta = plan.opciones.paquete_java.replace(".", "/")
    base_java = f"src/main/java/{paquete_ruta}"
    entidades_concretas = [e for e in plan.entidades if not e.es_abstracta]
    semillas_raiz, semillas_sub, seed_ids = _ordenar_semillas_y_fks(plan)
    payloads = _payloads_ejemplo(plan, seed_ids)

    sync_demo = {"operaciones": []}
    if entidades_concretas:
        primera = entidades_concretas[0]
        sync_demo["operaciones"].append(
            {
                "syncId": f"sync-demo-{primera.nombre_snake}-1",
                "entidad": primera.nombre,
                "operacion": "CREATE",
                "payload": json.loads(payloads[primera.nombre]),
            }
        )
    sync_payload_raw_json = json.dumps(json.dumps(sync_demo, ensure_ascii=False, indent=2), ensure_ascii=False)

    def r(ruta_rel: str) -> str:
        return f"{prefijo}{ruta_rel}"

    archivos: list[ArchivoGenerado] = [
        ArchivoGenerado(
            ruta=r("pom.xml"),
            contenido=env.get_template("pom.xml.j2").render(plan=plan),
            categoria="backend",
        ),
        ArchivoGenerado(
            ruta=r(f"{base_java}/Application.java"),
            contenido=env.get_template("Application.java.j2").render(plan=plan),
            categoria="backend",
        ),
        ArchivoGenerado(
            ruta=r(f"{base_java}/controller/SyncController.java"),
            contenido=env.get_template("SyncController.java.j2").render(
                plan=plan, entidades_concretas=entidades_concretas
            ),
            categoria="backend",
        ),
        ArchivoGenerado(
            ruta=r(f"{base_java}/controller/AsistenteController.java"),
            contenido=env.get_template("AsistenteController.java.j2").render(
                plan=plan, entidades_concretas=entidades_concretas
            ),
            categoria="backend",
        ),
        ArchivoGenerado(
            ruta=r(f"{base_java}/exception/GlobalExceptionHandler.java"),
            contenido=env.get_template("GlobalExceptionHandler.java.j2").render(plan=plan),
            categoria="backend",
        ),
        ArchivoGenerado(
            ruta=r("src/main/resources/application.yml"),
            contenido=env.get_template("application.yml.j2").render(plan=plan),
            categoria="backend",
        ),
        ArchivoGenerado(
            ruta=r("src/main/resources/data.sql"),
            contenido=env.get_template("data.sql.j2").render(
                plan=plan, semillas_raiz=semillas_raiz, semillas_subclases=semillas_sub
            ),
            categoria="backend",
        ),
        ArchivoGenerado(
            ruta=r("schema-postgresql.sql"),
            contenido=generar_ddl_postgresql(plan),
            categoria="backend",
        ),
        ArchivoGenerado(
            ruta=r("docker-compose.yml"),
            contenido=env.get_template("docker-compose.yml.j2").render(plan=plan),
            categoria="backend",
        ),
        ArchivoGenerado(
            ruta=r(".env.example"),
            contenido=env.get_template(".env.example.j2").render(plan=plan),
            categoria="backend",
        ),
        ArchivoGenerado(
            ruta=r("ejecutar.ps1"),
            contenido=env.get_template("ejecutar.ps1.j2").render(plan=plan),
            categoria="backend",
        ),
        ArchivoGenerado(
            ruta=r("ejecutar.sh"),
            contenido=env.get_template("ejecutar.sh.j2").render(plan=plan),
            categoria="backend",
        ),
        ArchivoGenerado(
            ruta=r("postman_collection.json"),
            contenido=env.get_template("postman_collection.json.j2").render(
                plan=plan,
                entidades_concretas=entidades_concretas,
                entidad_payloads=payloads,
                entidad_payloads_raw_json={k: json.dumps(v, ensure_ascii=False) for k, v in payloads.items()},
                sync_payload_raw_json=sync_payload_raw_json,
            ),
            categoria="backend",
        ),
        ArchivoGenerado(
            ruta=r("requests.http"),
            contenido=env.get_template("requests.http.j2").render(
                plan=plan, entidad_payloads=payloads
            ),
            categoria="backend",
        ),
        ArchivoGenerado(
            ruta=r("README.md"),
            contenido=env.get_template("README.md.j2").render(plan=plan),
            categoria="docs",
        ),
    ]

    for enumeracion in plan.enumeraciones:
        archivos.append(
            ArchivoGenerado(
                ruta=r(f"{base_java}/model/{enumeracion.nombre}.java"),
                contenido=env.get_template("Enum.java.j2").render(plan=plan, enumeracion=enumeracion),
                categoria="backend",
            )
        )

    for interfaz in plan.interfaces:
        archivos.append(
            ArchivoGenerado(
                ruta=r(f"{base_java}/model/{interfaz.nombre}.java"),
                contenido=env.get_template("Interface.java.j2").render(plan=plan, interfaz=interfaz),
                categoria="backend",
            )
        )

    for entidad in plan.entidades:
        archivos.append(
            ArchivoGenerado(
                ruta=r(f"{base_java}/model/{entidad.nombre}.java"),
                contenido=env.get_template("Entity.java.j2").render(plan=plan, entidad=entidad),
                categoria="backend",
            )
        )
        archivos.append(
            ArchivoGenerado(
                ruta=r(f"{base_java}/repository/{entidad.nombre}Repository.java"),
                contenido=env.get_template("Repository.java.j2").render(plan=plan, entidad=entidad),
                categoria="backend",
            )
        )
        if not entidad.es_abstracta:
            archivos.append(
                ArchivoGenerado(
                    ruta=r(f"{base_java}/dto/{entidad.nombre}Dto.java"),
                    contenido=env.get_template("Dto.java.j2").render(plan=plan, entidad=entidad),
                    categoria="backend",
                )
            )
            archivos.append(
                ArchivoGenerado(
                    ruta=r(f"{base_java}/service/{entidad.nombre}Service.java"),
                    contenido=env.get_template("Service.java.j2").render(plan=plan, entidad=entidad),
                    categoria="backend",
                )
            )
            archivos.append(
                ArchivoGenerado(
                    ruta=r(f"{base_java}/controller/{entidad.nombre}Controller.java"),
                    contenido=env.get_template("Controller.java.j2").render(plan=plan, entidad=entidad),
                    categoria="backend",
                )
            )

    return archivos


def renderizar_movil_flutter(plan: PlanGeneracion, prefijo: str = "") -> list[ArchivoGenerado]:
    env = _entorno("movil")
    c = plan.tema.colores
    colores_dart = {
        "primario": hex_a_dart_color(c.primario),
        "secundario": hex_a_dart_color(c.secundario),
        "fondo": hex_a_dart_color(c.fondo),
        "superficie": hex_a_dart_color(c.superficie),
        "texto": hex_a_dart_color(c.texto),
        "error": hex_a_dart_color(c.error),
        "exito": hex_a_dart_color(c.exito),
        "texto_sobre_primario": hex_a_dart_color(plan.wcag["texto_sobre_primario"]),
    }
    entidades_concretas = [e for e in plan.entidades if not e.es_abstracta]

    def r(ruta_rel: str) -> str:
        return f"{prefijo}{ruta_rel}"

    archivos: list[ArchivoGenerado] = [
        ArchivoGenerado(
            ruta=r("pubspec.yaml"),
            contenido=env.get_template("pubspec.yaml.j2").render(plan=plan),
            categoria="movil",
        ),
        ArchivoGenerado(
            ruta=r("android/app/src/main/AndroidManifest.xml"),
            contenido=env.get_template("AndroidManifest.xml.j2").render(plan=plan),
            categoria="movil",
        ),
        ArchivoGenerado(
            ruta=r("lib/main.dart"),
            contenido=env.get_template("main.dart.j2").render(plan=plan),
            categoria="movil",
        ),
        ArchivoGenerado(
            ruta=r("lib/theme/app_theme.dart"),
            contenido=env.get_template("app_theme.dart.j2").render(
                plan=plan, colores_dart=colores_dart
            ),
            categoria="movil",
        ),
        ArchivoGenerado(
            ruta=r("lib/services/local_store.dart"),
            contenido=env.get_template("local_store.dart.j2").render(plan=plan),
            categoria="movil",
        ),
        ArchivoGenerado(
            ruta=r("lib/services/sync_service.dart"),
            contenido=env.get_template("sync_service.dart.j2").render(plan=plan),
            categoria="movil",
        ),
        ArchivoGenerado(
            ruta=r("lib/services/voice_command_service.dart"),
            contenido=env.get_template("voice_command_service.dart.j2").render(plan=plan),
            categoria="movil",
        ),
        ArchivoGenerado(
            ruta=r("lib/screens/home_screen.dart"),
            contenido=env.get_template("home_screen.dart.j2").render(
                plan=plan, entidades_concretas=entidades_concretas
            ),
            categoria="movil",
        ),
        ArchivoGenerado(
            ruta=r("test/widget_test.dart"),
            contenido=env.get_template("widget_test.dart.j2").render(plan=plan),
            categoria="movil",
        ),
        ArchivoGenerado(
            ruta=r(".env.example"),
            contenido=env.get_template(".env.example.j2").render(plan=plan),
            categoria="movil",
        ),
        ArchivoGenerado(
            ruta=r("ejecutar.ps1"),
            contenido=env.get_template("ejecutar.ps1.j2").render(plan=plan),
            categoria="movil",
        ),
        ArchivoGenerado(
            ruta=r("README.md"),
            contenido=env.get_template("README.md.j2").render(plan=plan),
            categoria="docs",
        ),
    ]

    for ent in entidades_concretas:
        archivos.append(
            ArchivoGenerado(
                ruta=r(f"lib/models/{ent.nombre_snake}_model.dart"),
                contenido=env.get_template("entity_model.dart.j2").render(plan=plan, entidad=ent),
                categoria="movil",
            )
        )

    return archivos
