"""Configuración del transporte asíncrono de Channels, separada de la caché."""

from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


def host_redis_channels(url: str) -> dict:
    # channels_redis espera hasta 5 s en BZPOPMIN. redis-py reciente también
    # tiene un timeout de lectura de 5 s por defecto: sin margen, falla en reposo.
    timeout_minimo = 20.0
    partes = urlsplit(url)
    consulta = parse_qsl(partes.query, keep_blank_values=True)
    timeouts = [valor for clave, valor in consulta if clave == "socket_timeout" and valor]
    if timeouts and float(timeouts[0]) < timeout_minimo:
        # Redis da prioridad a los parámetros de la URL sobre los kwargs.
        consulta = [(clave, valor) for clave, valor in consulta if clave != "socket_timeout"]
        consulta.append(("socket_timeout", str(timeout_minimo)))
        url = urlunsplit(partes._replace(query=urlencode(consulta)))
    return {"address": url, "socket_timeout": timeout_minimo, "socket_connect_timeout": 5.0}
