"""Reglas del negocio de diagramas: validador QA, comparador y motor de operaciones.

Python puro: sin imports de Django ni infraestructura.
"""
from __future__ import annotations

import re
from collections import Counter

from pydantic import ValidationError

from .contratos import DiferenciaClase, DiferenciaVersiones, HallazgoValidacion, ResultadoValidacion
from .errores import ModeloUMLInvalido, NombreClaseDuplicado
from .modelo_uml import (
    TIPOS_DATO_ESTANDAR,
    AtributoUML,
    ClaseUML,
    EspecificacionMetodoUML,
    MetodoUML,
    ModeloUML,
    NotaUML,
    ParametroUML,
    RelacionUML,
    normalizar_tipo_elemento,
    normalizar_tipo_relacion,
    normalizar_visibilidad,
    normalizar_modelo_dict,
    nuevo_id,
)

PATRON_IDENTIFICADOR = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
PATRON_MULTIPLICIDAD = re.compile(r"^(\d+|\*)(\.\.(\d+|\*))?$")
_PALABRAS_CREDENCIAL = ("password", "passwd", "contrasena", "contraseña", "secret", "token")
_NOMBRES_CREDENCIAL_EXACTOS = {"clave", "clave_acceso", "pin", "pin_seguridad"}
_SUFIJOS_SEGUROS_HASH = ("hash", "cifrad", "encript", "digest", "salt")
_PALABRAS_MONETARIAS = (
    "precio", "monto", "total", "subtotal", "salario", "sueldo",
    "importe", "tarifa", "costo", "descuento", "saldo", "impuesto",
)


def _es_tipo_uml_valido(tipo_raw: str, nombres_clases: set[str]) -> bool:
    limpio = tipo_raw.strip().casefold()
    if not limpio or limpio in TIPOS_DATO_ESTANDAR or limpio in nombres_clases:
        return True
    if "<" in limpio and limpio.endswith(">"):
        base, resto = limpio.split("<", 1)
        internos = [p.strip() for p in resto[:-1].split(",") if p.strip()]
        if base.strip() in {"list", "set", "map", "collection", "optional"} and internos:
            return all(p in TIPOS_DATO_ESTANDAR or p in nombres_clases for p in internos)
    return False


def clave_relacion(rel: RelacionUML) -> tuple:
    """Identidad semántica: tipo, extremos y roles (etiqueta y multiplicidad se editan)."""
    if rel.tipo in {"herencia", "realizacion", "dependencia"}:
        return (rel.tipo, rel.origen_id, rel.destino_id)
    extremos = (
        (rel.origen_id, rel.rol_origen.strip().casefold()),
        (rel.destino_id, rel.rol_destino.strip().casefold()),
    )
    if rel.tipo == "asociacion":
        extremos = tuple(sorted(extremos))
    return (rel.tipo, extremos, rel.clase_asociativa_id)


def rechazar_relaciones_duplicadas_nuevas(anterior: ModeloUML, nuevo: ModeloUML) -> None:
    """No agregar duplicados; los modelos heredados se pueden editar y reparar."""
    previas = Counter(clave_relacion(r) for r in anterior.relaciones)
    actuales = Counter(clave_relacion(r) for r in nuevo.relaciones)
    if any(total > max(1, previas[clave]) for clave, total in actuales.items()):
        raise ModeloUMLInvalido("La relación ya existe. Edita sus multiplicidades/etiqueta o distingue las relaciones con roles distintos.")


def normalizar_titulo(titulo: str) -> str:
    limpio = " ".join((titulo or "").split())
    if len(limpio) < 2 or len(limpio) > 150:
        raise ModeloUMLInvalido("El título del diagrama debe tener entre 2 y 150 caracteres.")
    return limpio


def validar_modelo_uml(modelo: ModeloUML) -> ResultadoValidacion:
    """Ejecuta validación QA completa con explicaciones didácticas por hallazgo."""
    hallazgos: list[HallazgoValidacion] = []

    if not modelo.clases:
        hallazgos.append(
            HallazgoValidacion(
                codigo="DIAGRAMA_VACIO",
                severidad="advertencia",
                mensaje="El diagrama todavía no tiene clases.",
                explicacion="Se necesita al menos una clase para validar relaciones o generar código.",
                sugerencia="Agrega una clase desde la paleta izquierda o pídele una al asistente de IA.",
            )
        )
        return ResultadoValidacion(valido=True, puntaje=60, hallazgos=hallazgos)

    clases_por_id = {c.id: c for c in modelo.clases}
    nombres_clases = {c.nombre.strip().casefold() for c in modelo.clases}
    vistos: dict[str, ClaseUML] = {}

    for clase in modelo.clases:
        nombre = clase.nombre.strip()
        clave = nombre.casefold()
        if not PATRON_IDENTIFICADOR.match(nombre):
            hallazgos.append(
                HallazgoValidacion(
                    codigo="NOMBRE_CLASE_INVALIDO",
                    severidad="error",
                    mensaje=f"El nombre '{nombre}' no es un identificador válido.",
                    explicacion="Los nombres de clase deben empezar por letra y no contener espacios para compilar en Java y Dart.",
                    sugerencia="Usa PascalCase sin espacios ni tildes, por ejemplo 'DetallePedido'.",
                    elemento_id=clase.id,
                    elemento_nombre=nombre,
                )
            )
        if clave in vistos:
            hallazgos.append(
                HallazgoValidacion(
                    codigo="CLASE_DUPLICADA",
                    severidad="error",
                    mensaje=f"Hay más de una clase llamada '{nombre}'.",
                    explicacion="Dos clases con el mismo nombre provocan colisiones de tablas SQL y archivos Java/Dart.",
                    sugerencia="Renombra o fusiona una de las dos clases duplicadas.",
                    elemento_id=clase.id,
                    elemento_nombre=nombre,
                )
            )
        vistos[clave] = clase

        if clase.tipo_elemento == "enumeracion":
            if not clase.valores_enum:
                hallazgos.append(
                    HallazgoValidacion(
                        codigo="ENUM_SIN_VALORES",
                        severidad="error",
                        mensaje=f"La enumeración '{nombre}' no define valores.",
                        explicacion="Un enum en Java y Dart requiere al menos una constante (por ejemplo ACTIVO, INACTIVO).",
                        sugerencia="Agrega los valores de la enumeración en el panel inspector.",
                        elemento_id=clase.id,
                        elemento_nombre=nombre,
                    )
                )
            if clase.metodos:
                hallazgos.append(
                    HallazgoValidacion(
                        codigo="ENUM_CON_METODOS",
                        severidad="advertencia",
                        mensaje=f"La enumeración '{nombre}' contiene métodos.",
                        explicacion="En modelado de dominio simple los enums representan catálogos cerrados de valores.",
                        sugerencia="Mueve los métodos a la clase entidad que usa esta enumeración.",
                        elemento_id=clase.id,
                        elemento_nombre=nombre,
                    )
                )
            continue

        if clase.tipo_elemento == "clase" and not clase.atributos:
            hallazgos.append(
                HallazgoValidacion(
                    codigo="CLASE_SIN_ATRIBUTOS",
                    severidad="advertencia",
                    mensaje=f"La clase '{nombre}' no tiene atributos.",
                    explicacion="Una entidad sin atributos genera una tabla vacía y formularios sin campos.",
                    sugerencia="Añade al menos un identificador y los atributos principales de negocio.",
                    elemento_id=clase.id,
                    elemento_nombre=nombre,
                )
            )

        hereda = any(
            r.origen_id == clase.id and r.tipo == "herencia" for r in modelo.relaciones
        )
        tiene_pk = any(
            a.es_clave_primaria or a.nombre.strip().lower() == "id" for a in clase.atributos
        )
        if clase.tipo_elemento == "clase" and clase.atributos and not tiene_pk and not hereda:
            hallazgos.append(
                HallazgoValidacion(
                    codigo="SIN_CLAVE_PRIMARIA",
                    severidad="sugerencia",
                    mensaje=f"La clase '{nombre}' no declara explícitamente un atributo 'id' (PK).",
                    explicacion="Aunque el generador crea un id UUID por defecto, explicitar la PK mejora la trazabilidad UML.",
                    sugerencia="Marca un atributo como clave primaria o agrega '- id: UUID'.",
                    elemento_id=clase.id,
                    elemento_nombre=nombre,
                )
            )

        atributos_vistos: set[str] = set()
        for atr in clase.atributos:
            clave_atr = atr.nombre.strip().casefold()
            if clave_atr in atributos_vistos:
                hallazgos.append(
                    HallazgoValidacion(
                        codigo="ATRIBUTO_DUPLICADO",
                        severidad="error",
                        mensaje=f"Atributo duplicado '{atr.nombre}' en '{nombre}'.",
                        explicacion="Una clase no puede declarar dos propiedades con el mismo nombre.",
                        sugerencia="Elimina o renombra uno de los atributos repetidos.",
                        elemento_id=clase.id,
                        elemento_nombre=nombre,
                    )
                )
            atributos_vistos.add(clave_atr)
            if not _es_tipo_uml_valido(atr.tipo, nombres_clases):
                hallazgos.append(
                    HallazgoValidacion(
                        codigo="TIPO_NO_ESTANDAR",
                        severidad="advertencia",
                        mensaje=f"Tipo '{atr.tipo}' en '{nombre}.{atr.nombre}' no es estándar ni coincide con una clase.",
                        explicacion="Los generadores mapean tipos estándar (String, Integer, Double, Boolean, LocalDate, UUID) o clases/enums del diagrama.",
                        sugerencia="Cambia el tipo a uno estándar o crea la clase/enumeración referenciada.",
                        elemento_id=clase.id,
                        elemento_nombre=nombre,
                    )
                )
            tipo_low = atr.tipo.strip().casefold()
            es_credencial = (
                any(k in clave_atr for k in _PALABRAS_CREDENCIAL)
                or clave_atr in _NOMBRES_CREDENCIAL_EXACTOS
            )
            if (
                es_credencial
                and tipo_low == "string"
                and not any(s in clave_atr for s in _SUFIJOS_SEGUROS_HASH)
            ):
                hallazgos.append(
                    HallazgoValidacion(
                        codigo="SEGURIDAD_CREDENCIAL_PLANA",
                        severidad="advertencia",
                        mensaje=f"Seguridad: '{nombre}.{atr.nombre}' parece una credencial en texto plano.",
                        explicacion="Guardar contraseñas o secretos sin hash y exponerlos en DTOs REST viola OWASP ASVS.",
                        sugerencia="Renómbralo con sufijo '_hash' (Argon2id/BCrypt) y exclúyelo de las respuestas JSON.",
                        elemento_id=clase.id,
                        elemento_nombre=nombre,
                    )
                )
            if tipo_low in {"float", "double"} and any(k in clave_atr for k in _PALABRAS_MONETARIAS):
                hallazgos.append(
                    HallazgoValidacion(
                        codigo="PRECISION_MONETARIA",
                        severidad="advertencia",
                        mensaje=f"Precisión financiera: '{nombre}.{atr.nombre}' usa '{atr.tipo}' en un campo monetario.",
                        explicacion="Float y Double producen errores de redondeo binario IEEE-754 en sumas e impuestos.",
                        sugerencia="Usa 'BigDecimal' para mapear a NUMERIC(14,2) exacto en PostgreSQL y Java.",
                        elemento_id=clase.id,
                        elemento_nombre=nombre,
                    )
                )

        if len(clase.atributos) > 12 or len(clase.metodos) > 10:
            hallazgos.append(
                HallazgoValidacion(
                    codigo="ARQ_GOD_CLASS",
                    severidad="advertencia",
                    mensaje=(
                        f"Arquitectura (SRP): '{nombre}' concentra {len(clase.atributos)} atributos "
                        f"y {len(clase.metodos)} métodos."
                    ),
                    explicacion="Las clases sobrecargadas (God Class) dificultan pruebas, evolución y normalización 3FN.",
                    sugerencia="Divide responsabilidades cohesivas en entidades relacionadas o servicios de dominio.",
                    elemento_id=clase.id,
                    elemento_nombre=nombre,
                )
            )

        metodos_vistos: set[str] = set()
        for met in clase.metodos:
            clave_met = met.nombre.strip().casefold()
            if clave_met in metodos_vistos:
                hallazgos.append(
                    HallazgoValidacion(
                        codigo="METODO_DUPLICADO",
                        severidad="advertencia",
                        mensaje=f"Método duplicado '{met.nombre}' en '{nombre}'.",
                        explicacion="Dos métodos con el mismo nombre pueden causar colisión de rutas REST.",
                        sugerencia="Usa nombres descriptivos distintos para cada operación de negocio.",
                        elemento_id=clase.id,
                        elemento_nombre=nombre,
                    )
                )
            metodos_vistos.add(clave_met)
            if met.especificacion and met.especificacion.exposicion != "internal":
                if not met.especificacion.descripcion_funcional.strip():
                    hallazgos.append(
                        HallazgoValidacion(
                            codigo="METODO_SIN_DESCRIPCION",
                            severidad="sugerencia",
                            mensaje=f"El método '{nombre}.{met.nombre}' no describe su regla funcional.",
                            explicacion="Documentar precondiciones y reglas de negocio permite generar validaciones reales en Spring Boot y Flutter.",
                            sugerencia="Abre 'Reglas de negocio' del método y completa su especificación.",
                            elemento_id=clase.id,
                            elemento_nombre=nombre,
                        )
                    )

    # Relaciones y ciclos de herencia
    grafo_herencia: dict[str, list[str]] = {}
    relaciones_vistas = set()
    for rel in modelo.relaciones:
        clave = clave_relacion(rel)
        if clave in relaciones_vistas:
            hallazgos.append(HallazgoValidacion(
                codigo="RELACION_DUPLICADA", severidad="error",
                mensaje="Hay una relación duplicada entre las mismas clases.",
                explicacion="Una relación con los mismos extremos, tipo, roles y etiqueta se representa una sola vez.",
                sugerencia="Elimina la relación repetida o distingue su significado mediante roles o etiquetas.",
                elemento_id=rel.id,
            ))
        relaciones_vistas.add(clave)
        if rel.origen_id not in clases_por_id or rel.destino_id not in clases_por_id:
            hallazgos.append(
                HallazgoValidacion(
                    codigo="RELACION_COLGANTE",
                    severidad="error",
                    mensaje="Existe una relación conectada a una clase inexistente.",
                    explicacion="Una relación huérfana rompe la exportación XMI y el mapeo JPA.",
                    sugerencia="Elimina la relación o vuelve a conectarla a clases válidas.",
                    elemento_id=rel.id,
                )
            )
            continue

        if rel.tipo in {"herencia", "realizacion"}:
            if rel.origen_id == rel.destino_id:
                hallazgos.append(
                    HallazgoValidacion(
                        codigo="AUTO_HERENCIA",
                        severidad="error",
                        mensaje=f"La clase '{clases_por_id[rel.origen_id].nombre}' hereda de sí misma.",
                        explicacion="La herencia cíclica es inválida en UML 2.5 y en Java/Dart.",
                        sugerencia="Elimina la autorrelación de herencia.",
                        elemento_id=rel.id,
                    )
                )
            grafo_herencia.setdefault(rel.origen_id, []).append(rel.destino_id)
        elif rel.tipo in {"asociacion", "dirigida", "agregacion", "composicion"}:
            if not rel.multiplicidad_origen and not rel.multiplicidad_destino:
                hallazgos.append(
                    HallazgoValidacion(
                        codigo="RELACION_SIN_MULTIPLICIDAD",
                        severidad="sugerencia",
                        mensaje=(
                            f"La relación {rel.tipo} entre '{clases_por_id[rel.origen_id].nombre}' "
                            f"y '{clases_por_id[rel.destino_id].nombre}' no especifica multiplicidades."
                        ),
                        explicacion="Sin multiplicidades (ej. 1 a 0..*), el generador JPA debe asumir @ManyToOne.",
                        sugerencia="Define multiplicidad en ambos extremos (1, 0..1, 1..*, 0..*).",
                        elemento_id=rel.id,
                    )
                )
            for mult in (rel.multiplicidad_origen, rel.multiplicidad_destino):
                if mult and not PATRON_MULTIPLICIDAD.match(mult.strip()):
                    hallazgos.append(
                        HallazgoValidacion(
                            codigo="MULTIPLICIDAD_INVALIDA",
                            severidad="advertencia",
                            mensaje=f"Multiplicidad '{mult}' con formato no estándar.",
                            explicacion="UML 2.5 usa formas como 1, *, 0..1, 0..*, 1..*.",
                            sugerencia="Corrige la multiplicidad a un rango UML válido.",
                            elemento_id=rel.id,
                        )
                    )

    if _tiene_ciclo(grafo_herencia):
        hallazgos.append(
            HallazgoValidacion(
                codigo="HERENCIA_CICLICA",
                severidad="error",
                mensaje="Se detectó un ciclo en la jerarquía de herencia/realización.",
                explicacion="Una clase no puede ser directa o indirectamente superclase de sí misma.",
                sugerencia="Rompe el ciclo eliminando o invirtiendo una flecha de herencia.",
            )
        )

    errores = sum(1 for h in hallazgos if h.severidad == "error")
    advertencias = sum(1 for h in hallazgos if h.severidad == "advertencia")
    sugerencias = sum(1 for h in hallazgos if h.severidad == "sugerencia")
    puntaje = max(0, min(100, 100 - errores * 25 - advertencias * 8 - sugerencias * 3))
    return ResultadoValidacion(valido=(errores == 0), puntaje=puntaje, hallazgos=hallazgos)


def _tiene_ciclo(grafo: dict[str, list[str]]) -> bool:
    estado: dict[str, int] = {}  # 1 visitando, 2 visitado

    def dfs(nodo: str) -> bool:
        estado[nodo] = 1
        for vecino in grafo.get(nodo, []):
            if estado.get(vecino) == 1:
                return True
            if estado.get(vecino, 0) == 0 and dfs(vecino):
                return True
        estado[nodo] = 2
        return False

    return any(dfs(nodo) for nodo in grafo if estado.get(nodo, 0) == 0)


def comparar_modelos(anterior: ModeloUML, actual: ModeloUML) -> DiferenciaVersiones:
    """Calcula diferencias estructuradas entre dos versiones de un diagrama."""
    mapa_ant = {c.nombre: c for c in anterior.clases}
    mapa_act = {c.nombre: c for c in actual.clases}

    agregadas = sorted(n for n in mapa_act if n not in mapa_ant)
    eliminadas = sorted(n for n in mapa_ant if n not in mapa_act)
    modificadas: list[DiferenciaClase] = []

    for nombre in sorted(n for n in mapa_act if n in mapa_ant):
        c1, c2 = mapa_ant[nombre], mapa_act[nombre]
        atrs_1 = {f"{a.visibilidad} {a.nombre}: {a.tipo}" for a in c1.atributos}
        atrs_2 = {f"{a.visibilidad} {a.nombre}: {a.tipo}" for a in c2.atributos}
        mets_1 = {m.firma() for m in c1.metodos}
        mets_2 = {m.firma() for m in c2.metodos}
        detalles: list[str] = []
        if c1.tipo_elemento != c2.tipo_elemento:
            detalles.append(f"Tipo cambió de {c1.tipo_elemento} a {c2.tipo_elemento}")
        if c1.valores_enum != c2.valores_enum:
            detalles.append("Valores de enumeración actualizados")
        if atrs_1 != atrs_2 or mets_1 != mets_2 or detalles:
            modificadas.append(
                DiferenciaClase(
                    nombre=nombre,
                    atributos_agregados=sorted(atrs_2 - atrs_1),
                    atributos_eliminados=sorted(atrs_1 - atrs_2),
                    metodos_agregados=sorted(mets_2 - mets_1),
                    metodos_eliminados=sorted(mets_1 - mets_2),
                    cambios_detalle=detalles,
                )
            )

    def firma_rel(modelo: ModeloUML, rel: RelacionUML) -> str:
        c_o = modelo.buscar_clase_por_id(rel.origen_id)
        c_d = modelo.buscar_clase_por_id(rel.destino_id)
        nom_o = c_o.nombre if c_o else rel.origen_id
        nom_d = c_d.nombre if c_d else rel.destino_id
        mult = f" [{rel.multiplicidad_origen}..{rel.multiplicidad_destino}]" if (rel.multiplicidad_origen or rel.multiplicidad_destino) else ""
        return f"{nom_o} --({rel.tipo})--> {nom_d}{mult}"

    rels_ant = {firma_rel(anterior, r) for r in anterior.relaciones}
    rels_act = {firma_rel(actual, r) for r in actual.relaciones}
    notas_ant = {n.texto for n in anterior.notas}
    notas_act = {n.texto for n in actual.notas}

    return DiferenciaVersiones(
        clases_agregadas=agregadas,
        clases_eliminadas=eliminadas,
        clases_modificadas=modificadas,
        relaciones_agregadas=sorted(rels_act - rels_ant),
        relaciones_eliminadas=sorted(rels_ant - rels_act),
        notas_cambiadas=len(notas_ant.symmetric_difference(notas_act)),
    )


def _hay_colision(modelo: ModeloUML, x: float, y: float, ancho: float = 250.0, alto: float = 190.0) -> bool:
    for c in modelo.clases:
        cw = float(c.ancho or 230.0) + 24.0
        ch = max(float(c.alto or 150.0), 110.0 + len(c.atributos) * 18.0 + len(c.metodos) * 18.0) + 24.0
        if x < c.x + cw and x + ancho > c.x and y < c.y + ch and y + alto > c.y:
            return True
    return False


def _alto_estimado_clase(clase: ClaseUML) -> float:
    return max(float(clase.alto or 140.0), 104.0 + max(1, len(clase.atributos)) * 18.0 + max(1, len(clase.metodos)) * 18.0)


def _ancho_estimado_clase(clase: ClaseUML) -> float:
    return max(230.0, float(clase.ancho or 230.0))


def _separar_solapamientos_preservando_mapa(modelo: ModeloUML) -> ModeloUML:
    """Ajusta posiciones provenientes de una foto conservando su distribución relativa sin solapes."""
    xs = [c.x for c in modelo.clases]
    ys = [c.y for c in modelo.clases]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    rango_x = max(1.0, max_x - min_x)
    rango_y = max(1.0, max_y - min_y)

    # Escala cómoda según la cantidad de cajas para dar aire a las conexiones ortogonales.
    objetivo_x = max(760.0, min(1280.0, len(modelo.clases) * 185.0))
    objetivo_y = max(520.0, min(920.0, len(modelo.clases) * 135.0))
    for c in modelo.clases:
        nx = (c.x - min_x) / rango_x if max_x > min_x else 0.5
        ny = (c.y - min_y) / rango_y if max_y > min_y else 0.5
        c.x = round(80.0 + nx * objetivo_x, 1)
        c.y = round(70.0 + ny * objetivo_y, 1)

    margen_x, margen_y = 84.0, 72.0
    for _ in range(48):
        hubo_colision = False
        for i in range(len(modelo.clases)):
            a = modelo.clases[i]
            aw, ah = _ancho_estimado_clase(a), _alto_estimado_clase(a)
            for j in range(i + 1, len(modelo.clases)):
                b = modelo.clases[j]
                bw, bh = _ancho_estimado_clase(b), _alto_estimado_clase(b)
                acx, acy = a.x + aw / 2.0, a.y + ah / 2.0
                bcx, bcy = b.x + bw / 2.0, b.y + bh / 2.0
                req_x = (aw + bw) / 2.0 + margen_x
                req_y = (ah + bh) / 2.0 + margen_y
                dx = bcx - acx
                dy = bcy - acy
                solape_x = req_x - abs(dx)
                solape_y = req_y - abs(dy)
                if solape_x > 0 and solape_y > 0:
                    hubo_colision = True
                    if solape_x <= solape_y:
                        dir_x = 1.0 if dx >= 0 else -1.0
                        paso = solape_x / 2.0 + 2.0
                        a.x -= dir_x * paso
                        b.x += dir_x * paso
                    else:
                        dir_y = 1.0 if dy >= 0 else -1.0
                        paso = solape_y / 2.0 + 2.0
                        a.y -= dir_y * paso
                        b.y += dir_y * paso
        if not hubo_colision:
            break

    desp_x = 80.0 - min(c.x for c in modelo.clases)
    desp_y = 70.0 - min(c.y for c in modelo.clases)
    for c in modelo.clases:
        c.x = round(max(40.0, c.x + desp_x), 1)
        c.y = round(max(40.0, c.y + desp_y), 1)
    return modelo


def organizar_posiciones_modelo(
    modelo: ModeloUML,
    *,
    preservar_posicion_relativa: bool = False,
) -> ModeloUML:
    """Distribuye clases sin superposiciones: conserva el mapa de la foto o arma jerarquía sin cruces."""
    if len(modelo.clases) <= 1:
        return modelo
    if preservar_posicion_relativa:
        return _separar_solapamientos_preservando_mapa(modelo)

    clases_por_id = {c.id: c for c in modelo.clases}
    dirigidos: dict[str, list[str]] = {c.id: [] for c in modelo.clases}
    grado_entrada_dir: dict[str, int] = {c.id: 0 for c in modelo.clases}
    vecinos_no_dir: dict[str, list[str]] = {c.id: [] for c in modelo.clases}
    grado_total: dict[str, int] = {c.id: 0 for c in modelo.clases}

    for rel in modelo.relaciones:
        if rel.origen_id not in clases_por_id or rel.destino_id not in clases_por_id or rel.origen_id == rel.destino_id:
            continue
        grado_total[rel.origen_id] += 1
        grado_total[rel.destino_id] += 1
        if rel.tipo in {"herencia", "realizacion"}:
            padre, hijo = rel.destino_id, rel.origen_id
            if hijo not in dirigidos[padre]:
                dirigidos[padre].append(hijo)
                grado_entrada_dir[hijo] += 1
        elif rel.tipo in {"composicion", "agregacion", "dirigida", "dependencia"}:
            padre, hijo = rel.origen_id, rel.destino_id
            if hijo not in dirigidos[padre]:
                dirigidos[padre].append(hijo)
                grado_entrada_dir[hijo] += 1
        else:
            if rel.destino_id not in vecinos_no_dir[rel.origen_id]:
                vecinos_no_dir[rel.origen_id].append(rel.destino_id)
            if rel.origen_id not in vecinos_no_dir[rel.destino_id]:
                vecinos_no_dir[rel.destino_id].append(rel.origen_id)

    # Construimos jerarquía por componentes conexas eligiendo raíces con mayor peso jerárquico/grado.
    niveles: dict[str, int] = {}
    padres_por_nodo: dict[str, list[str]] = {c.id: [] for c in modelo.clases}
    orden_candidatas = sorted(
        modelo.clases,
        key=lambda c: (
            0 if grado_entrada_dir[c.id] == 0 and len(dirigidos[c.id]) > 0 else 1,
            -grado_total[c.id],
            c.nombre.casefold(),
        ),
    )

    for semilla in orden_candidatas:
        if semilla.id in niveles:
            continue
        niveles[semilla.id] = 0
        cola = [semilla.id]
        while cola:
            actual_id = cola.pop(0)
            niv_actual = niveles[actual_id]
            siguientes = list(dirigidos[actual_id]) + [
                v for v in vecinos_no_dir[actual_id] if v not in dirigidos[actual_id]
            ]
            for hid in siguientes:
                if hid not in niveles:
                    niveles[hid] = niv_actual + 1
                    padres_por_nodo[hid].append(actual_id)
                    cola.append(hid)
                elif niveles[hid] == niv_actual + 1 and actual_id not in padres_por_nodo[hid]:
                    padres_por_nodo[hid].append(actual_id)

    por_nivel: dict[int, list[ClaseUML]] = {}
    for c in modelo.clases:
        por_nivel.setdefault(niveles[c.id], []).append(c)

    # Ordenar cada nivel por baricentro de padres para minimizar cruces y alinear hojas bajo su padre.
    pos_x_por_id: dict[str, float] = {}
    sep_x = 90.0
    sep_y = 96.0
    ancho_por_nivel: dict[int, float] = {}
    orden_por_nivel: dict[int, list[ClaseUML]] = {}

    for niv in sorted(por_nivel):
        fila = list(por_nivel[niv])
        if niv == 0:
            fila.sort(key=lambda c: (-grado_total[c.id], c.nombre.casefold()))
        else:
            def _bary(clase: ClaseUML) -> tuple[float, int, str]:
                ps = [pos_x_por_id[pid] for pid in padres_por_nodo[clase.id] if pid in pos_x_por_id]
                centro_padre = sum(ps) / len(ps) if ps else 0.0
                return (centro_padre, -grado_total[clase.id], clase.nombre.casefold())

            fila.sort(key=_bary)
        orden_por_nivel[niv] = fila
        ancho_fila = sum(_ancho_estimado_clase(c) for c in fila) + sep_x * max(0, len(fila) - 1)
        ancho_por_nivel[niv] = ancho_fila
        cursor_tmp = 0.0
        for c in fila:
            w = _ancho_estimado_clase(c)
            pos_x_por_id[c.id] = cursor_tmp + w / 2.0
            cursor_tmp += w + sep_x

    max_ancho = max(ancho_por_nivel.values(), default=300.0)
    cursor_y = 70.0
    for niv in sorted(orden_por_nivel):
        fila = orden_por_nivel[niv]
        alto_fila = max(_alto_estimado_clase(c) for c in fila)
        # Si un nivel tiene menos elementos que el anterior y cada uno tiene padre único, alinearlo bajo su padre.
        if niv > 0 and all(len(padres_por_nodo[c.id]) == 1 and padres_por_nodo[c.id][0] in pos_x_por_id for c in fila):
            deseadas = []
            for c in fila:
                w = _ancho_estimado_clase(c)
                cx_padre = pos_x_por_id[padres_por_nodo[c.id][0]]
                deseadas.append([c, round(cx_padre - w / 2.0, 1), w])
            deseadas.sort(key=lambda item: item[1])
            for idx in range(1, len(deseadas)):
                min_x_req = deseadas[idx - 1][1] + deseadas[idx - 1][2] + sep_x
                if deseadas[idx][1] < min_x_req:
                    deseadas[idx][1] = round(min_x_req, 1)
            for c, x_final, w in deseadas:
                c.x = max(80.0, x_final)
                c.y = round(cursor_y, 1)
                pos_x_por_id[c.id] = c.x + w / 2.0
        else:
            offset_x = 80.0 + max(0.0, (max_ancho - ancho_por_nivel[niv]) / 2.0)
            cursor_x = offset_x
            for c in fila:
                w = _ancho_estimado_clase(c)
                c.x = round(cursor_x, 1)
                c.y = round(cursor_y, 1)
                pos_x_por_id[c.id] = c.x + w / 2.0
                cursor_x += w + sep_x
        cursor_y += alto_fila + sep_y

    return modelo


def _calcular_posicion_libre(
    modelo: ModeloUML,
    cerca_de: str | None = None,
    direccion: str = "right",
) -> tuple[float, float]:
    """Calcula coordenadas garantizadas sin superposición sobre clases existentes."""
    dx, dy = 290.0, 230.0
    candidatos: list[tuple[float, float]] = []
    if cerca_de:
        ref = modelo.buscar_clase_por_nombre(cerca_de)
        if ref:
            dir_norm = (direccion or "right").strip().lower()
            orden = {
                "left": [(-dx, 0), (0, dy), (dx, 0), (0, -dy)],
                "izquierda": [(-dx, 0), (0, dy), (dx, 0), (0, -dy)],
                "above": [(0, -dy), (dx, 0), (-dx, 0), (0, dy)],
                "up": [(0, -dy), (dx, 0), (-dx, 0), (0, dy)],
                "arriba": [(0, -dy), (dx, 0), (-dx, 0), (0, dy)],
                "below": [(0, dy), (dx, 0), (-dx, 0), (0, -dy)],
                "down": [(0, dy), (dx, 0), (-dx, 0), (0, -dy)],
                "bottom": [(0, dy), (dx, 0), (-dx, 0), (0, -dy)],
                "abajo": [(0, dy), (dx, 0), (-dx, 0), (0, -dy)],
            }.get(dir_norm, [(dx, 0), (0, dy), (dx, dy), (-dx, 0), (0, -dy)])
            for ox, oy in orden:
                candidatos.append((max(40.0, ref.x + ox), max(40.0, ref.y + oy)))

    for fila in range(8):
        for col in range(4):
            candidatos.append((80.0 + col * dx, 80.0 + fila * dy))

    for cx, cy in candidatos:
        if not _hay_colision(modelo, cx, cy):
            return (cx, cy)

    n = len(modelo.clases)
    return (80.0 + (n % 4) * dx, 80.0 + (n // 4) * dy)


def aplicar_operaciones_modelo(
    modelo: ModeloUML,
    operaciones: list[dict],
) -> tuple[ModeloUML, list[str]]:
    """Aplica una lista de acciones tipadas sobre una copia del ModeloUML."""
    nuevo = ModeloUML.model_validate(modelo.a_dict())
    resumenes: list[str] = []

    for op in operaciones:
        tipo = str(op.get("tipo") or op.get("action_type") or op.get("action") or "").strip().lower()
        datos = op.get("datos") or op.get("payload") or op

        if tipo in {"crear_clase", "create_class"}:
            nombre = str(datos.get("nombre") or datos.get("className") or "").strip()
            if not nombre:
                continue
            if nuevo.buscar_clase_por_nombre(nombre):
                raise NombreClaseDuplicado(f"Ya existe una clase llamada '{nombre}'.")
            x, y = _calcular_posicion_libre(
                nuevo,
                cerca_de=datos.get("near") or datos.get("cerca_de"),
                direccion=datos.get("direction") or datos.get("direccion") or "right",
            )
            if isinstance(datos.get("x"), (int, float)) and isinstance(datos.get("y"), (int, float)):
                x, y = float(datos["x"]), float(datos["y"])
            atributos = []
            for a in datos.get("atributos", datos.get("attributes", [])) or []:
                if isinstance(a, dict) and a.get("nombre"):
                    atributos.append(
                        AtributoUML(
                            nombre=str(a["nombre"]).strip(),
                            tipo=str(a.get("tipo") or a.get("data_type") or "String"),
                            visibilidad=normalizar_visibilidad(a.get("visibilidad") or a.get("visibility"), "-"),
                            requerido=bool(a.get("requerido", a.get("is_required", False))),
                            es_clave_primaria=bool(
                                a.get("es_clave_primaria", str(a["nombre"]).strip().lower() == "id")
                            ),
                            es_estatico=bool(a.get("es_estatico", False)),
                        )
                    )
            metodos = []
            for m in datos.get("metodos", datos.get("methods", [])) or []:
                if isinstance(m, dict) and m.get("nombre"):
                    params = [
                        ParametroUML(
                            nombre=str(p.get("nombre") or p.get("name") or "valor"),
                            tipo=str(p.get("tipo") or p.get("data_type") or "String"),
                        )
                        for p in (m.get("parametros") or m.get("parameters") or [])
                        if isinstance(p, dict)
                    ]
                    espec = (
                        EspecificacionMetodoUML.model_validate(m["especificacion"])
                        if isinstance(m.get("especificacion"), dict)
                        else None
                    )
                    metodos.append(
                        MetodoUML(
                            nombre=str(m["nombre"]).strip(),
                            tipo_retorno=str(m.get("tipo_retorno") or m.get("return_type") or "void"),
                            visibilidad=normalizar_visibilidad(m.get("visibilidad") or m.get("visibility"), "+"),
                            parametros=params,
                            especificacion=espec,
                        )
                    )
            tipo_elem = normalizar_tipo_elemento(datos.get("tipo_elemento") or datos.get("element_type"))
            clase = ClaseUML(
                id=str(datos.get("id") or nuevo_id("cls")),
                nombre=nombre,
                tipo_elemento=tipo_elem,
                estereotipo=str(datos.get("estereotipo") or datos.get("stereotype") or ""),
                descripcion=str(datos.get("descripcion") or ""),
                x=x,
                y=y,
                atributos=atributos,
                metodos=metodos,
                valores_enum=list(datos.get("valores_enum") or []),
            )
            nuevo.clases.append(clase)
            resumenes.append(f"Creó la {tipo_elem} {nombre}")

        elif tipo in {"renombrar_clase", "actualizar_clase", "update_class", "rename_class"}:
            objetivo = _resolver_clase(nuevo, datos)
            if not objetivo:
                continue
            nuevo_nombre = str(datos.get("nuevo_nombre") or datos.get("newName") or datos.get("nombre") or "").strip()
            if nuevo_nombre and nuevo_nombre.casefold() != objetivo.nombre.casefold():
                if nuevo.buscar_clase_por_nombre(nuevo_nombre):
                    raise NombreClaseDuplicado(f"Ya existe una clase llamada '{nuevo_nombre}'.")
                anterior_nom = objetivo.nombre
                objetivo.nombre = nuevo_nombre
                resumenes.append(f"Renombró {anterior_nom} a {nuevo_nombre}")
            if datos.get("tipo_elemento") or datos.get("element_type"):
                objetivo.tipo_elemento = normalizar_tipo_elemento(
                    datos.get("tipo_elemento") or datos.get("element_type")
                )
            if "estereotipo" in datos:
                objetivo.estereotipo = str(datos["estereotipo"] or "")
            if "valores_enum" in datos and isinstance(datos["valores_enum"], list):
                objetivo.valores_enum = [str(v).strip() for v in datos["valores_enum"] if str(v).strip()]

        elif tipo in {"mover_clase", "move_class"}:
            objetivo = _resolver_clase(nuevo, datos)
            if not objetivo:
                continue
            x, y = _calcular_posicion_libre(
                nuevo,
                cerca_de=datos.get("near") or datos.get("cerca_de"),
                direccion=datos.get("direction") or datos.get("direccion") or "right",
            )
            if isinstance(datos.get("x"), (int, float)) and isinstance(datos.get("y"), (int, float)):
                x, y = float(datos["x"]), float(datos["y"])
            objetivo.x, objetivo.y = x, y
            resumenes.append(f"Movió la clase {objetivo.nombre}")

        elif tipo in {"eliminar_clase", "delete_class"}:
            objetivo = _resolver_clase(nuevo, datos)
            if not objetivo:
                continue
            nuevo.clases = [c for c in nuevo.clases if c.id != objetivo.id]
            nuevo.relaciones = [
                r for r in nuevo.relaciones
                if r.origen_id != objetivo.id
                and r.destino_id != objetivo.id
                and r.clase_asociativa_id != objetivo.id
            ]
            resumenes.append(f"Eliminó la clase {objetivo.nombre}")

        elif tipo in {"crear_atributo", "create_attribute", "add_attribute"}:
            objetivo = _resolver_clase(nuevo, datos)
            nombre_atr = str(datos.get("nombre") or datos.get("attribute_name") or "").strip()
            if not nombre_atr:
                continue
            if not objetivo:
                clase_ref = str(datos.get("clase") or datos.get("class_name") or "").strip()
                raise ModeloUMLInvalido(f"La clase '{clase_ref}' no existe en el diagrama.")
            if any(a.nombre.casefold() == nombre_atr.casefold() for a in objetivo.atributos):
                raise ModeloUMLInvalido(
                    f"El atributo '{nombre_atr}' ya existe en la clase '{objetivo.nombre}'."
                )
            objetivo.atributos.append(
                AtributoUML(
                    nombre=nombre_atr,
                    tipo=str(datos.get("tipo") or datos.get("data_type") or "String"),
                    visibilidad=normalizar_visibilidad(datos.get("visibilidad") or datos.get("visibility"), "-"),
                    requerido=bool(datos.get("requerido", datos.get("is_required", False))),
                    es_clave_primaria=bool(
                        datos.get("es_clave_primaria", nombre_atr.lower() == "id")
                    ),
                    es_estatico=bool(datos.get("es_estatico", False)),
                )
            )
            resumenes.append(f"Agregó atributo {nombre_atr} a {objetivo.nombre}")

        elif tipo in {"eliminar_atributo", "delete_attribute"}:
            objetivo = _resolver_clase(nuevo, datos)
            nombre_atr = str(datos.get("nombre") or datos.get("attribute_name") or "").strip().casefold()
            if objetivo and nombre_atr:
                objetivo.atributos = [a for a in objetivo.atributos if a.nombre.casefold() != nombre_atr]
                resumenes.append(f"Eliminó atributo {nombre_atr} de {objetivo.nombre}")

        elif tipo in {"crear_metodo", "create_method", "add_method"}:
            objetivo = _resolver_clase(nuevo, datos)
            nombre_met = str(datos.get("nombre") or datos.get("method_name") or "").strip()
            if not objetivo or not nombre_met:
                continue
            params = [
                ParametroUML(
                    nombre=str(p.get("nombre") or p.get("name") or "valor"),
                    tipo=str(p.get("tipo") or p.get("data_type") or "String"),
                )
                for p in (datos.get("parametros") or datos.get("parameters") or [])
                if isinstance(p, dict)
            ]
            espec = (
                EspecificacionMetodoUML.model_validate(datos["especificacion"])
                if isinstance(datos.get("especificacion"), dict)
                else None
            )
            objetivo.metodos.append(
                MetodoUML(
                    nombre=nombre_met,
                    tipo_retorno=str(datos.get("tipo_retorno") or datos.get("return_type") or "void"),
                    visibilidad=normalizar_visibilidad(datos.get("visibilidad") or datos.get("visibility"), "+"),
                    parametros=params,
                    especificacion=espec,
                )
            )
            resumenes.append(f"Agregó método {nombre_met}() a {objetivo.nombre}")

        elif tipo in {"actualizar_especificacion_metodo", "update_method_specification"}:
            objetivo = _resolver_clase(nuevo, datos)
            nombre_met = str(datos.get("metodo") or datos.get("method_name") or "").strip().casefold()
            if objetivo and nombre_met:
                for m in objetivo.metodos:
                    if m.nombre.casefold() == nombre_met or m.id == datos.get("metodo_id"):
                        m.especificacion = EspecificacionMetodoUML.model_validate(
                            datos.get("especificacion") or {}
                        )
                        resumenes.append(f"Especificó reglas de negocio en {objetivo.nombre}.{m.nombre}")
                        break

        elif tipo in {"eliminar_metodo", "delete_method"}:
            objetivo = _resolver_clase(nuevo, datos)
            nombre_met = str(datos.get("nombre") or datos.get("method_name") or "").strip().casefold()
            if objetivo and nombre_met:
                coincidencias = [m for m in objetivo.metodos if m.nombre.casefold() == nombre_met]
                if datos.get("metodo_id"):
                    coincidencias = [m for m in coincidencias if m.id == str(datos["metodo_id"])]
                if len(coincidencias) > 1:
                    raise ModeloUMLInvalido("Hay métodos sobrecargados. Especifica cuál firma deseas eliminar.")
                if coincidencias:
                    objetivo.metodos = [m for m in objetivo.metodos if m.id != coincidencias[0].id]
                    resumenes.append(f"Eliminó método {nombre_met} de {objetivo.nombre}")

        elif tipo in {"crear_relacion", "create_relationship", "create_relation"}:
            origen = _resolver_clase_por_ref(
                nuevo, datos.get("origen_id") or datos.get("source_class_id"), datos.get("origen") or datos.get("source")
            )
            destino = _resolver_clase_por_ref(
                nuevo, datos.get("destino_id") or datos.get("target_class_id"), datos.get("destino") or datos.get("target")
            )
            if not origen or not destino:
                continue
            clase_asoc = _resolver_clase_por_ref(
                nuevo, datos.get("clase_asociativa_id"), datos.get("clase_asociativa")
            )
            rel = RelacionUML(
                origen_id=origen.id,
                destino_id=destino.id,
                tipo=normalizar_tipo_relacion(datos.get("tipo_relacion") or datos.get("relationship_type") or datos.get("tipo")),
                etiqueta=str(datos.get("etiqueta") or datos.get("label") or ""),
                multiplicidad_origen=str(datos.get("multiplicidad_origen") or datos.get("source_cardinality") or ""),
                multiplicidad_destino=str(datos.get("multiplicidad_destino") or datos.get("target_cardinality") or ""),
                rol_origen=str(datos.get("rol_origen") or ""),
                rol_destino=str(datos.get("rol_destino") or ""),
                clase_asociativa_id=clase_asoc.id if clase_asoc else None,
            )
            if any(clave_relacion(r) == clave_relacion(rel) for r in nuevo.relaciones):
                raise ModeloUMLInvalido(
                    f"Ya existe una relación de tipo {rel.tipo} entre «{origen.nombre}» y «{destino.nombre}». "
                    "Edita la relación existente o agrega roles distintos para diferenciarlas."
                )
            nuevo.relaciones.append(rel)
            resumenes.append(f"Relacionó {origen.nombre} con {destino.nombre} ({rel.tipo})")

        elif tipo in {"actualizar_relacion", "update_relationship", "update_relation"}:
            rel_id = str(datos.get("relacion_id") or datos.get("id") or "").strip()
            objetivo_rel = next((r for r in nuevo.relaciones if r.id == rel_id), None) if rel_id else None
            if not objetivo_rel:
                origen = _resolver_clase_por_ref(
                    nuevo, datos.get("origen_id") or datos.get("source_class_id"), datos.get("origen") or datos.get("source")
                )
                destino = _resolver_clase_por_ref(
                    nuevo, datos.get("destino_id") or datos.get("target_class_id"), datos.get("destino") or datos.get("target")
                )
                if origen and destino:
                    objetivo_rel = next(
                        (
                            r for r in nuevo.relaciones
                            if (r.origen_id == origen.id and r.destino_id == destino.id)
                            or (r.origen_id == destino.id and r.destino_id == origen.id)
                        ),
                        None,
                    )
            if not objetivo_rel:
                continue
            if datos.get("tipo_relacion") or datos.get("relationship_type") or datos.get("tipo"):
                objetivo_rel.tipo = normalizar_tipo_relacion(
                    datos.get("tipo_relacion") or datos.get("relationship_type") or datos.get("tipo")
                )
            if "etiqueta" in datos or "label" in datos:
                objetivo_rel.etiqueta = str(datos.get("etiqueta") if "etiqueta" in datos else datos.get("label") or "")
            if "multiplicidad_origen" in datos or "source_cardinality" in datos:
                objetivo_rel.multiplicidad_origen = str(
                    datos.get("multiplicidad_origen") if "multiplicidad_origen" in datos else datos.get("source_cardinality") or ""
                )
            if "multiplicidad_destino" in datos or "target_cardinality" in datos:
                objetivo_rel.multiplicidad_destino = str(
                    datos.get("multiplicidad_destino") if "multiplicidad_destino" in datos else datos.get("target_cardinality") or ""
                )
            if "rol_origen" in datos:
                objetivo_rel.rol_origen = str(datos.get("rol_origen") or "")
            if "rol_destino" in datos:
                objetivo_rel.rol_destino = str(datos.get("rol_destino") or "")
            resumenes.append(f"Actualizó relación ({objetivo_rel.tipo})")

        elif tipo in {"eliminar_relacion", "delete_relationship"}:
            rel_id = str(datos.get("relacion_id") or datos.get("id") or "").strip()
            objetivo_rel = next((r for r in nuevo.relaciones if r.id == rel_id), None) if rel_id else None
            if not objetivo_rel:
                origen = _resolver_clase_por_ref(
                    nuevo, datos.get("origen_id") or datos.get("source_class_id"), datos.get("origen") or datos.get("source")
                )
                destino = _resolver_clase_por_ref(
                    nuevo, datos.get("destino_id") or datos.get("target_class_id"), datos.get("destino") or datos.get("target")
                )
                if origen and destino:
                    objetivo_rel = next(
                        (
                            r for r in nuevo.relaciones
                            if (r.origen_id == origen.id and r.destino_id == destino.id)
                            or (r.origen_id == destino.id and r.destino_id == origen.id)
                        ),
                        None,
                    )
            if objetivo_rel:
                nuevo.relaciones = [r for r in nuevo.relaciones if r.id != objetivo_rel.id]
                resumenes.append("Eliminó relación")

        elif tipo in {"crear_nota", "create_note"}:
            texto = str(datos.get("texto") or datos.get("text") or "Nota UML").strip()
            nuevo.notas.append(NotaUML(texto=texto))
            resumenes.append("Agregó una nota UML")

    return nuevo, resumenes


def previsualizar_operaciones_modelo(modelo: dict, operaciones: list[dict]) -> tuple[dict, list[str]]:
    """Simula todo el lote; una operación inválida o vacía impide aplicarlo parcialmente."""
    try:
        actual = normalizar_modelo_dict(modelo)
        resumenes = []
        if not operaciones:
            raise ModeloUMLInvalido("La propuesta no contiene operaciones.")
        for indice, operacion in enumerate(operaciones, 1):
            nuevo, cambios = aplicar_operaciones_modelo(actual, [operacion])
            if not cambios or nuevo.a_dict() == actual.a_dict():
                raise ModeloUMLInvalido(
                    f"La operación {indice} ({operacion.get('tipo', '')}) no produce cambios. "
                    "Comprueba que el elemento existe y que la instrucción es válida."
                )
            resumenes.extend(cambios)
            actual = nuevo
        return actual.a_dict(), resumenes
    except (ValidationError, TypeError, AttributeError, ValueError) as exc:
        raise ModeloUMLInvalido("La propuesta contiene datos UML inválidos.") from exc


def _resolver_clase(modelo: ModeloUML, datos: dict) -> ClaseUML | None:
    return _resolver_clase_por_ref(
        modelo,
        datos.get("clase_id") or datos.get("target_id") or datos.get("targetElementId"),
        datos.get("clase") or datos.get("class_name") or datos.get("oldName") or datos.get("nombre"),
    )


def _resolver_clase_por_ref(
    modelo: ModeloUML,
    clase_id: str | None,
    nombre: str | None,
) -> ClaseUML | None:
    if clase_id:
        encontrada = modelo.buscar_clase_por_id(str(clase_id))
        if encontrada:
            return encontrada
    if nombre:
        return modelo.buscar_clase_por_nombre(str(nombre))
    return None
