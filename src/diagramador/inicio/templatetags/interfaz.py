from django import template

register = template.Library()


@register.filter(name="iniciales")
def iniciales(nombre: str | None) -> str:
    """Extrae las iniciales de las dos primeras palabras de un nombre en mayúsculas.

    Ejemplos:
        'Ana Pérez' -> 'AP'
        'Jose' -> 'J'
        '' -> '?'
    """
    if not nombre or not isinstance(nombre, str):
        return "?"
    partes = [p.strip() for p in nombre.strip().split() if p.strip()]
    if not partes:
        return "?"
    if len(partes) == 1:
        return partes[0][:1].upper()
    return f"{partes[0][:1]}{partes[1][:1]}".upper()
