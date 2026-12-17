"""Adaptadores de embeddings reales; el contenedor decide cuál utilizar."""
import math

import httpx


def _normalizar(vectores, cantidad):
    if not isinstance(vectores, list) or len(vectores) != cantidad:
        return None
    salida = []
    dimension = None
    for vector in vectores:
        if not isinstance(vector, list) or not 64 <= len(vector) <= 4096:
            return None
        if dimension is None:
            dimension = len(vector)
        if len(vector) != dimension:
            return None
        try:
            valores = [float(v) for v in vector]
            norma = math.sqrt(sum(v * v for v in valores))
            if not math.isfinite(norma) or norma <= 0:
                return None
            salida.append([v / norma for v in valores])
        except (ValueError, TypeError, OverflowError):
            return None
    return salida


class EmbeddingsOllama:
    def __init__(self, url: str, modelo: str):
        self.url = url.rstrip("/")
        self.modelo = modelo
        self.nombre = f"ollama:{modelo}"

    def generar(self, textos: list[str]) -> list[list[float]] | None:
        try:
            with httpx.Client(timeout=12.0) as cliente:
                res = cliente.post(f"{self.url}/api/embed", json={"model": self.modelo, "input": textos})
                res.raise_for_status()
                return _normalizar(res.json().get("embeddings"), len(textos))
        except (httpx.HTTPError, ValueError, TypeError):
            return None


class EmbeddingsCompatibles:
    def __init__(self, url: str, clave: str, modelo: str):
        self.url = url.rstrip("/")
        self.clave = clave
        self.modelo = modelo
        self.nombre = f"nube:{modelo}"

    def generar(self, textos: list[str]) -> list[list[float]] | None:
        try:
            with httpx.Client(timeout=12.0) as cliente:
                res = cliente.post(
                    f"{self.url}/embeddings",
                    headers={"Authorization": f"Bearer {self.clave}"},
                    json={"model": self.modelo, "input": textos},
                )
                res.raise_for_status()
                datos = res.json()["data"]
                if all(isinstance(d, dict) and "index" in d for d in datos):
                    datos = sorted(datos, key=lambda d: d["index"])
                return _normalizar([d["embedding"] for d in datos], len(textos))
        except (httpx.HTTPError, ValueError, TypeError, KeyError):
            return None
