"""
Enriquece la lista de negocios que trajo Overpass con rating y cantidad
de reseñas desde la Places API (New) de Google.

IMPORTANTE: en Google Cloud Console tenés que tener habilitada la API
llamada "Places API (New)" (NO la vieja "Places API" a secas) para el
proyecto de tu API key. Si te da error "REQUEST_DENIED" mencionando una
API "legacy", es por eso.

Estrategia MVP:
Un solo llamado a Text Search (New) por negocio, pidiendo (via
X-Goog-FieldMask) solo rating y userRatingCount, que son los dos únicos
campos que necesitamos. Eso mantiene el costo por request en el tier
más barato ("Basic").

Si un negocio no matchea (nombre distinto en Google, no existe, etc.)
queda con rating=None y reviews=0, y el score lo trata como "sin datos"
en vez de romper.
"""

import os
import time
import requests

SEARCH_TEXT_URL = "https://places.googleapis.com/v1/places:searchText"


def _get_api_key() -> str:
    api_key = os.environ.get("GOOGLE_PLACES_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Falta GOOGLE_PLACES_API_KEY en las variables de entorno. "
            "Revisá tu archivo .env"
        )
    return api_key


def validar_configuracion_places() -> None:
    """Falla antes de consultar otras fuentes si Places no esta configurado."""
    _get_api_key()


def _buscar_rating(nombre: str, lat: float, lon: float, api_key: str) -> tuple[float | None, int]:
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        # Pedimos SOLO estos dos campos para mantener el costo mínimo (tier "Basic")
        "X-Goog-FieldMask": "places.rating,places.userRatingCount",
    }
    body = {
        "textQuery": nombre,
        "locationBias": {
            "circle": {
                "center": {"latitude": lat, "longitude": lon},
                "radius": 200.0,
            }
        },
        "maxResultCount": 1,
    }

    resp = requests.post(SEARCH_TEXT_URL, json=body, headers=headers, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    places = data.get("places", [])
    if not places:
        return None, 0

    lugar = places[0]
    return lugar.get("rating"), lugar.get("userRatingCount", 0)


def enriquecer_con_ratings(negocios: list[dict], pausa_segundos: float = 0.1) -> list[dict]:
    """
    Recibe la lista de negocios de overpass_client.buscar_competencia()
    y le agrega "rating" y "reviews" a cada uno (in place + devuelve la lista).
    """
    api_key = _get_api_key()

    for negocio in negocios:
        # Si OSM no tiene el nombre cargado (pasa seguido con negocios chicos),
        # NO lo buscamos en Google Places: buscar literalmente "Sin nombre"
        # devuelve matches falsos/irrelevantes que contaminan el score con
        # datos de un negocio que no tiene nada que ver.
        if not negocio.get("nombre") or negocio["nombre"] == "Sin nombre":
            negocio["rating"] = None
            negocio["reviews"] = 0
            continue

        try:
            rating, reviews = _buscar_rating(negocio["nombre"], negocio["lat"], negocio["lon"], api_key)
        except requests.RequestException:
            # Si falla una request puntual, no tiramos abajo toda la demo
            rating, reviews = None, 0

        negocio["rating"] = rating
        negocio["reviews"] = reviews

        # Para no pasarnos de rate-limit en vivo
        time.sleep(pausa_segundos)

    return negocios


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()

    # Prueba rápida manual (requiere GOOGLE_PLACES_API_KEY seteada)
    ejemplo = [{"nombre": "Starbucks", "lat": -32.9468, "lon": -60.6393}]
    print(enriquecer_con_ratings(ejemplo))
