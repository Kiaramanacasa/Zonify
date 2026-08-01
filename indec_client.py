"""
4ta variable del score (opcional, "si da el tiempo" según el PDF original):
densidad poblacional real del Censo 2022, por radio censal de INDEC.

IMPORTANTE — leer antes de usar:
El Censo argentino no releva ingresos, así que no existe un "poder
adquisitivo" oficial descargable. Lo que SÍ está disponible como dato real
y verificable es la densidad poblacional por radio censal, que usamos como
proxy razonable de tránsito/demanda potencial de la zona (no es lo mismo
que poder adquisitivo, y hay que aclararlo así en la demo si preguntan).

Este módulo NO llama a ninguna API en vivo. Lee un archivo GeoJSON local
que hay que descargar una sola vez a mano, porque:
  1. INDEC no tiene un endpoint público estable y simple para esto.
  2. Un archivo local no se puede caer en medio de la demo.

CÓMO CONSEGUIR EL ARCHIVO (hacer esto UNA vez, antes del hackathon):
  1. Ir a: https://ri.conicet.gov.ar/handle/11336/284095
     (dataset: "Argentina (2022) radios censales con datos de cantidad de
     población y densidad de población", Boccolini 2026, CONICET)
  2. Descargar el archivo (puede venir como .geojson, .shp o .gpkg — si es
     shapefile o geopackage, abrirlo una vez en QGIS gratis y exportarlo
     como GeoJSON, que es lo que este código espera).
  3. Si el archivo es de todo el país y pesa mucho, recortarlo a la
     provincia de Santa Fe antes de exportar (en QGIS: Vector > Herramientas
     de extracción > Extraer por ubicación/atributo), para que cargue rápido.
  4. Guardar el resultado como: data/radios_censales.geojson
     (crear la carpeta "data" en la raíz del proyecto si no existe)

Si el nombre del campo de densidad en el archivo no coincide con los que
probamos automáticamente más abajo, correr:
    python3 indec_client.py --listar-campos
para ver los nombres reales de las columnas y decirle a Claude cuál usar.
"""

import json
import os

from shapely.geometry import shape, Point
from shapely.strtree import STRtree

from config import RUTA_RADIOS_CENSALES_GEOJSON

# Nombres de campo candidatos para la densidad poblacional (hab/ha).
# El dataset de CONICET no tiene un esquema 100% estandarizado documentado
# públicamente, así que probamos varias variantes razonables.
CAMPOS_DENSIDAD_CANDIDATOS = [
    "densHabHa",  # confirmado en diccionario_atributos_radios.csv (Boccolini/CONICET)
    "densidad_pobl",
    "densidad_pob",
    "dens_pob_ha",
    "dens_hab_ha",
    "densidad",
    "dens_pobl",
    "densidad_ha",
    "dens_pob",
]

_cache = {"tree": None, "geoms": None, "props": None}


def _cargar_datos():
    """Carga el GeoJSON local una sola vez (cachea en memoria para no
    releer el archivo en cada llamado dentro del mismo proceso)."""
    if _cache["tree"] is not None:
        return _cache["tree"], _cache["geoms"], _cache["props"]

    if not os.path.exists(RUTA_RADIOS_CENSALES_GEOJSON):
        raise FileNotFoundError(
            f"No se encontró el archivo '{RUTA_RADIOS_CENSALES_GEOJSON}'. "
            "Hay que descargarlo a mano una vez — ver las instrucciones "
            "arriba en este mismo archivo (indec_client.py)."
        )

    with open(RUTA_RADIOS_CENSALES_GEOJSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    geoms = []
    props = []
    for feature in data["features"]:
        geoms.append(shape(feature["geometry"]))
        props.append(feature.get("properties", {}))

    tree = STRtree(geoms)

    _cache["tree"] = tree
    _cache["geoms"] = geoms
    _cache["props"] = props
    return tree, geoms, props


def _detectar_campo_densidad(propiedades: dict) -> str | None:
    for campo in CAMPOS_DENSIDAD_CANDIDATOS:
        if campo in propiedades:
            return campo
    return None


def obtener_densidad_zona(lat: float, lon: float) -> float | None:
    """
    Devuelve la densidad poblacional (hab/ha) del radio censal que
    contiene el punto (lat, lon), o None si:
      - el archivo local no existe (no se descargó todavía), o
      - el punto cae fuera de la cobertura del dataset, o
      - no se pudo detectar el campo de densidad en el archivo.

    Nunca lanza una excepción hacia afuera por datos faltantes — score.py
    está preparado para tratar None como "sin dato" y usar la fórmula
    original de 3 variables en ese caso.
    """
    try:
        tree, geoms, props = _cargar_datos()
    except FileNotFoundError:
        return None

    punto = Point(lon, lat)  # GeoJSON es (lon, lat), OJO con el orden

    indices_candidatos = tree.query(punto)
    for idx in indices_candidatos:
        geom = geoms[idx]
        if geom.contains(punto):
            propiedades = props[idx]
            campo = _detectar_campo_densidad(propiedades)
            if campo is None:
                return None
            valor = propiedades.get(campo)
            return float(valor) if valor is not None else None

    return None  # el punto no cayó en ningún radio del archivo


if __name__ == "__main__":
    import sys

    if "--listar-campos" in sys.argv:
        try:
            _, _, props = _cargar_datos()
        except FileNotFoundError as e:
            print(f"❌ {e}")
            sys.exit(1)
        print("Campos disponibles en el archivo (primer feature):")
        for campo in props[0].keys():
            print(f"  - {campo}")
        sys.exit(0)

    # Prueba rápida manual: coordenadas del centro de Rosario
    densidad = obtener_densidad_zona(-32.9468, -60.6393)
    print(f"Densidad en el punto de prueba: {densidad}")
