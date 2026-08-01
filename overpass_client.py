"""
Consulta Overpass API (OpenStreetMap) para traer los negocios existentes
de un rubro determinado dentro de un radio, a partir de un punto (lat, lon).

Gratis, sin API key. El endpoint público tiene rate-limit compartido con
todo el mundo, así que para la demo en vivo conviene tener resultados de
respaldo ya guardados (ver riesgos en el PDF).
"""

import requests
import time
from config import RUBROS

OVERPASS_URL = "https://overpass-api.de/api/interpreter"


def buscar_competencia(lat: float, lon: float, rubro: str, radio_metros: int) -> list[dict]:
    """
    Devuelve una lista de negocios: [{"nombre": str, "lat": float, "lon": float}, ...]
    para el rubro y radio dados, a partir de OpenStreetMap.
    """
    if rubro not in RUBROS:
        raise ValueError(
            f"Rubro '{rubro}' no está mapeado en config.RUBROS. "
            f"Opciones disponibles: {list(RUBROS.keys())}"
        )

    tags = RUBROS[rubro]["osm"]

    # Armamos una query Overpass QL que busca nodos/ways con cualquiera
    # de los tags asociados al rubro, dentro del radio
    bloques = []
    for clave, valor in tags:
        bloques.append(f'node["{clave}"="{valor}"](around:{radio_metros},{lat},{lon});')
        bloques.append(f'way["{clave}"="{valor}"](around:{radio_metros},{lat},{lon});')

    separador = "\n      "
    bloques_texto = separador.join(bloques)
    query = f"""
    [out:json][timeout:25];
    (
      {bloques_texto}
    );
    out center tags;
    """

    headers = {
        # overpass-api.de empezó a rechazar con 406 los requests sin un
        # User-Agent descriptivo (el genérico "python-requests/x.x" no sirve)
        "User-Agent": "ZonaClara-Hackathon/0.1 (contacto@ejemplo.com)",
        "Accept": "application/json",
        "Accept-Encoding": "gzip, deflate, br",
    }

    data = None
    ultimo_error = None

    for intento in range(1, 4):  # hasta 3 intentos
        try:
            resp = requests.post(OVERPASS_URL, data={"data": query}, headers=headers, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            break  # si funcionó, salimos del loop
        except Exception as e:
            ultimo_error = e
            print(f"  Intento {intento}/3 falló: {e}")
            if intento < 3:
                time.sleep(3)  # esperamos 3 segundos antes de reintentar

    if data is None:
        raise ultimo_error

    negocios = []
    for el in data.get("elements", []):
        nombre = el.get("tags", {}).get("name", "Sin nombre")

        if el["type"] == "node":
            nlat, nlon = el["lat"], el["lon"]
        else:
            # los "way" traen el centro en "center" porque pedimos "out center"
            centro = el.get("center", {})
            nlat, nlon = centro.get("lat"), centro.get("lon")

        if nlat is None or nlon is None:
            continue

        negocios.append({"nombre": nombre, "lat": nlat, "lon": nlon})

    return negocios


if __name__ == "__main__":
    # Prueba rápida manual
    resultados = buscar_competencia(-32.9468, -60.6393, "cafeteria", 500)
    print(f"Encontrados: {len(resultados)}")
    for r in resultados[:5]:
        print(r)