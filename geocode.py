"""
Convierte una dirección de texto en (lat, lon) usando Nominatim
(el geocoder gratuito de OpenStreetMap). No requiere API key.

OJO: Nominatim pide un User-Agent identificable y tiene un límite de
uso razonable (~1 request/segundo). Para la demo alcanza sobrado.
"""

import requests

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"


def geocodificar(direccion: str) -> tuple[float, float]:
    """
    Devuelve (lat, lon) para una dirección dada.
    Lanza ValueError si no encuentra resultados.
    """
    params = {
        "q": direccion,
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
        raise ValueError(f"No se pudo geocodificar la dirección: '{direccion}'")

    lat = float(data[0]["lat"])
    lon = float(data[0]["lon"])
    return lat, lon


if __name__ == "__main__":
    # Prueba rápida manual
    lat, lon = geocodificar("Córdoba 1500, Rosario, Argentina")
    print(f"lat={lat}, lon={lon}")
