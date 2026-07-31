"""
Configuración central de ZonaClara.

- RUBROS: mapea un rubro "humano" a los tags que hay que buscar en
  OpenStreetMap (Overpass) y al "type" equivalente de Google Places.
  Sumá acá cualquier rubro nuevo que necesites para la demo.

- Parámetros de normalización del score: son los "topes" contra los que
  se compara la demanda y la saturación de una zona. Son un punto de
  partida razonable para una ciudad como Rosario, NO están calibrados
  con datos reales todavía (eso queda como próximo paso, tal cual dice
  el PDF).
"""

RUBROS = {
    "cafeteria": {
        "osm": [("amenity", "cafe")],
        "google_type": "cafe",
    },
    "kiosco": {
        "osm": [("shop", "kiosk"), ("shop", "convenience")],
        "google_type": "convenience_store",
    },
    "farmacia": {
        "osm": [("amenity", "pharmacy")],
        "google_type": "pharmacy",
    },
    "restaurante": {
        "osm": [("amenity", "restaurant")],
        "google_type": "restaurant",
    },
    "peluqueria": {
        "osm": [("shop", "hairdresser")],
        "google_type": "hair_care",
    },
    "ropa": {
        "osm": [("shop", "clothes")],
        "google_type": "clothing_store",
    },
    "panaderia": {
        "osm": [("shop", "bakery")],
        "google_type": "bakery",
    },
    "gimnasio": {
        "osm": [("leisure", "fitness_centre")],
        "google_type": "gym",
    },
}

# Radio de búsqueda por defecto (metros)
RADIO_DEFAULT_METROS = 500

# --- Parámetros de normalización (ajustables sin tocar la lógica) ---

# Cantidad de reseñas totales en la zona a partir de la cual consideramos
# "demanda máxima" (satura el score de demanda en 1.0)
DEMANDA_CAP_RESENAS = 500

# Cantidad de negocios del mismo rubro en el radio a partir de la cual
# consideramos "saturación máxima" (satura el score de saturación en 1.0)
SATURACION_CAP_NEGOCIOS = 15

# Pesos de la fórmula (ver PDF: 40/40/20)
PESO_DEMANDA = 40
PESO_SATURACION = 40
PESO_OPORTUNIDAD = 20

# Rating "neutro" a usar cuando un negocio no tiene rating en Google Places
RATING_NEUTRO = 3.5
