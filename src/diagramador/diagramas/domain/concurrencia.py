"""Reglas puras para detectar los elementos afectados por una edición UML."""


def ids_elementos_modificados(anterior: dict, nuevo: dict) -> set[str]:
    tocados: set[str] = set()
    for tipo in ("clases", "relaciones", "notas"):
        antes = {str(e["id"]): e for e in anterior.get(tipo, []) if e.get("id")}
        despues = {str(e["id"]): e for e in nuevo.get(tipo, []) if e.get("id")}
        for eid in antes.keys() | despues.keys():
            a, b = antes.get(eid), despues.get(eid)
            if a == b:
                continue
            tocados.add(eid)
            if tipo == "relaciones":
                for relacion in (a, b):
                    if relacion:
                        tocados.update(str(relacion[k]) for k in (
                            "origen_id", "destino_id", "clase_asociativa_id"
                        ) if relacion.get(k))
    return tocados
