"""Política de seguridad y validación de acciones propuestas por la IA.

La IA propone; el backend valida cada acción contra el modelo actual y exige
confirmación humana antes de modificar el lienzo.
"""
from __future__ import annotations

from diagramador.asistente_ia.domain.contratos import (
    TIPOS_ACCION_PERMITIDOS,
    AccionPlanificada,
)


MAPA_TIPOS_NORMALIZADOS = {
    "number": "Double",
    "num": "Double",
    "float": "Double",
    "decimal": "BigDecimal",
    "money": "BigDecimal",
    "currency": "BigDecimal",
    "int": "Integer",
    "bool": "Boolean",
    "str": "String",
    "text": "String",
    "varchar": "String",
    "date": "LocalDate",
    "datetime": "LocalDateTime",
    "timestamp": "LocalDateTime",
    "void": "void",
}


def _normalizar_tipo_dato(valor: str | None, *, defecto: str = "String") -> str:
    limpio = str(valor or "").strip()
    if not limpio:
        return defecto
    return MAPA_TIPOS_NORMALIZADOS.get(limpio.lower(), limpio)


def _normalizar_atributo_crudo(raw) -> dict | None:
    if isinstance(raw, dict):
        nombre = str(raw.get("nombre") or raw.get("name") or "").strip()
        if not nombre:
            return None
        return {
            **raw,
            "nombre": nombre,
            "tipo": _normalizar_tipo_dato(raw.get("tipo") or raw.get("data_type") or raw.get("type")),
        }
    if isinstance(raw, str) and raw.strip():
        txt = raw.strip().lstrip("+-#~ ").strip()
        if ":" in txt:
            n, t = txt.split(":", 1)
            return {"nombre": n.strip(), "tipo": _normalizar_tipo_dato(t)}
        return {"nombre": txt.split()[0], "tipo": "String"}
    return None


def _normalizar_parametro_crudo(raw) -> dict | None:
    if isinstance(raw, dict):
        nombre = str(raw.get("nombre") or raw.get("name") or "").strip()
        if not nombre:
            return None
        return {
            "nombre": nombre,
            "tipo": _normalizar_tipo_dato(raw.get("tipo") or raw.get("data_type") or raw.get("type")),
        }
    if isinstance(raw, str) and raw.strip():
        txt = raw.strip()
        if ":" in txt:
            n, t = txt.split(":", 1)
            return {"nombre": n.strip(), "tipo": _normalizar_tipo_dato(t)}
        return {"nombre": txt.split()[0], "tipo": "String"}
    return None


def filtrar_y_validar_acciones(
    acciones: list[AccionPlanificada],
    modelo_actual: dict,
    *,
    limite: int = 20,
) -> tuple[list[AccionPlanificada], list[str]]:
    """Valida y normaliza acciones propuestas por el LLM, descartando las mal formadas."""
    clases_existentes = {
        (c.get("nombre") or "").strip().lower() for c in (modelo_actual.get("clases") or [])
    }
    validadas: list[AccionPlanificada] = []
    advertencias: list[str] = []

    if len(acciones) > limite:
        advertencias.append(f"Se recibieron {len(acciones)} acciones; límite: {limite}.")
    for ac in acciones[:limite]:
        tipo = (ac.tipo or "").strip().lower()
        if tipo not in TIPOS_ACCION_PERMITIDOS:
            advertencias.append(f"Se descartó acción no soportada: {tipo}")
            continue
        datos = dict(ac.datos or {})
        explicacion = (ac.explicacion or "").strip()

        if tipo == "crear_clase":
            nombre = datos.get("nombre") or datos.get("className")
            if not isinstance(nombre, str):
                continue
            nombre = nombre.strip()
            if not nombre:
                continue
            datos["nombre"] = nombre
            if isinstance(datos.get("atributos"), list):
                datos["atributos"] = [
                    norm for a in datos["atributos"] if (norm := _normalizar_atributo_crudo(a))
                ]
            if isinstance(datos.get("metodos"), list):
                metodos_norm = []
                for m in datos["metodos"]:
                    if isinstance(m, dict) and m.get("nombre"):
                        mc = dict(m)
                        mc["tipo_retorno"] = _normalizar_tipo_dato(
                            mc.get("tipo_retorno") or mc.get("return_type"), defecto="void"
                        )
                        if isinstance(mc.get("parametros"), list):
                            mc["parametros"] = [
                                np for p in mc["parametros"] if (np := _normalizar_parametro_crudo(p))
                            ]
                        metodos_norm.append(mc)
                datos["metodos"] = metodos_norm
            if not explicacion:
                explicacion = f"Crear {datos.get('tipo_elemento', 'clase')} «{nombre}»"
            clases_existentes.add(nombre.lower())
        elif tipo == "renombrar_clase":
            if not datos.get("actual") and datos.get("clase"):
                datos["actual"] = datos["clase"]
            if not datos.get("nuevo") and datos.get("nuevo_nombre"):
                datos["nuevo"] = datos["nuevo_nombre"]
            if not datos.get("actual") or not datos.get("nuevo"):
                continue
            if not explicacion:
                explicacion = f"Renombrar «{datos['actual']}» a «{datos['nuevo']}»"
        elif tipo == "eliminar_clase":
            if not datos.get("nombre") and datos.get("clase"):
                datos["nombre"] = datos["clase"]
            if not datos.get("nombre"):
                continue
            if not explicacion:
                explicacion = f"Eliminar clase «{datos['nombre']}» y sus relaciones"
        elif tipo in {"agregar_atributo", "eliminar_atributo"}:
            if not datos.get("clase") or not datos.get("nombre"):
                continue
            if tipo == "agregar_atributo":
                datos["tipo"] = str(datos.get("tipo") or datos.get("data_type") or "String").strip()
            if not explicacion:
                verbo = "Agregar" if tipo == "agregar_atributo" else "Eliminar"
                explicacion = f"{verbo} atributo {datos['nombre']} de «{datos['clase']}»"
        elif tipo in {"agregar_metodo", "eliminar_metodo"}:
            if not datos.get("clase") or not datos.get("nombre"):
                continue
            if isinstance(datos.get("parametros"), list):
                datos["parametros"] = [
                    np for p in datos["parametros"] if (np := _normalizar_parametro_crudo(p))
                ]
            if not explicacion:
                verbo = "Agregar" if tipo == "agregar_metodo" else "Eliminar"
                explicacion = f"{verbo} método {datos['nombre']}() de «{datos['clase']}»"
        elif tipo == "crear_relacion":
            if not datos.get("tipo_relacion") and datos.get("tipo"):
                datos["tipo_relacion"] = datos["tipo"]
            if not datos.get("origen") or not datos.get("destino"):
                continue
            if not explicacion:
                explicacion = (
                    f"Relacionar «{datos['origen']}» → «{datos['destino']}» ({datos.get('tipo_relacion', 'asociacion')})"
                )
        elif tipo == "actualizar_relacion":
            if not datos.get("tipo_relacion") and datos.get("tipo"):
                datos["tipo_relacion"] = datos["tipo"]
            if not datos.get("relacion_id") and not (datos.get("origen") and datos.get("destino")):
                continue
            if not explicacion:
                et = f"«{datos.get('origen', '')}» → «{datos.get('destino', '')}»" if datos.get("origen") else datos.get("relacion_id", "")
                explicacion = f"Actualizar relación {et}"
        elif tipo == "agregar_nota":
            if not datos.get("texto"):
                continue
            if not explicacion:
                explicacion = "Agregar nota explicativa UML"
        elif tipo == "especificar_metodo":
            if not datos.get("clase") or not datos.get("metodo"):
                continue
            if not explicacion:
                explicacion = f"Definir reglas de negocio en {datos['clase']}.{datos['metodo']}()"

        validadas.append(AccionPlanificada(tipo=tipo, explicacion=explicacion, datos=datos))

    return validadas, advertencias


def evaluar_riesgo_acciones(acciones: list[AccionPlanificada]) -> str:
    tipos = {a.tipo for a in acciones}
    if tipos & {"eliminar_clase", "eliminar_relacion", "eliminar_atributo", "eliminar_metodo"}:
        return "alto"
    if len(acciones) >= 5:
        return "medio"
    return "bajo"
