"""
Convierte una dirección de texto en (lat, lon) usando Nominatim
(el geocoder gratuito de OpenStreetMap). No requiere API key.

OJO: Nominatim pide un User-Agent identificable y tiene un límite de
uso razonable (~1 request/segundo). Para la demo alcanza sobrado.
"""

import re

import requests

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"


def normalizar_direccion_rosario(direccion: str) -> str:
    """Convierte expresiones coloquiales en una consulta postal de Rosario."""
    normalizada = " ".join(direccion.strip().split())
    normalizada = re.sub(
        r"\b(?:a\s+la\s+altura\s+del?|a\s+la\s+altura\s+de|altura|al)\s+(\d+)",
        r"\1",
        normalizada,
        flags=re.IGNORECASE,
    )
    normalizada = re.sub(r"\s*,\s*", ", ", normalizada).strip(" ,")
    if "rosario" not in normalizada.lower():
        normalizada += ", Rosario"
    return normalizada


def geocodificar(direccion: str) -> tuple[float, float]:
    """
    Devuelve (lat, lon) para una dirección dada.
    Lanza ValueError si no encuentra resultados.
    """
    direccion_normalizada = normalizar_direccion_rosario(direccion)
    consulta = direccion_normalizada
    if "santa fe" not in consulta.lower():
        consulta += ", Santa Fe, Argentina"

    params = {
        "q": consulta,
        "format": "json",
        "limit": 1,
        "viewbox": "-60.80,-32.85,-60.60,-33.10",  # bounding box de Rosario
        "bounded": 1,  # fuerza a que el resultado esté DENTRO de ese box
    }
    headers = {
        # Nominatim requiere un User-Agent que identifique la app
        "User-Agent": "ZonaClara-Hackathon/0.1 (contacto@ejemplo.com)"
    }

    resp = requests.get(NOMINATIM_URL, params=params, headers=headers, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    if not data:
        raise ValueError(
            f"No se pudo geocodificar la direccion: '{direccion_normalizada}'"
        )

    lat = float(data[0]["lat"])
    lon = float(data[0]["lon"])
    return lat, lon


if __name__ == "__main__":
    # Prueba rápida manual
    lat, lon = geocodificar("Córdoba 1500, Rosario, Argentina")
    print(f"lat={lat}, lon={lon}")
