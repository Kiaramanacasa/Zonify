"""
Ubify — MVP para el hackathon.

Uso:
    python main.py --direccion "Córdoba 1500, Rosario, Argentina" --rubro cafeteria

Flujo (tal cual el PDF):
    1. Geocodificar la dirección -> (lat, lon)              [Nominatim]
    2. Traer competencia en el radio                        [Overpass/OSM]
    3. Enriquecer con rating/reseñas                        [Google Places]
    4. Calcular el score (fórmula 40/40/20)                 [local, sin API]
    5. Generar explicación en lenguaje simple                [Gemini]
"""
import argparse
import hashlib
import json
import sys
import os
from datetime import datetime

from dotenv import load_dotenv

from config import RADIO_DEFAULT_METROS, RUBROS
from geocode import geocodificar
from overpass_client import buscar_competencia
from places_client import enriquecer_con_ratings, validar_configuracion_places
from indec_client import obtener_densidad_zona
from score import calcular_score, generar_senales
from gemini_client import generar_explicacion

CACHE_DIR = ".cache/competencia"
FIXTURE_CACHE_DIR = "cache"


def ruta_cache(lat, lon, rubro, radio_metros):
    clave = f"{round(lat, 6)}|{round(lon, 6)}|{rubro}|{radio_metros}"
    nombre = hashlib.sha256(clave.encode("utf-8")).hexdigest()[:20]
    return os.path.join(CACHE_DIR, f"{nombre}.json")


def ruta_cache_demo(lat, lon, rubro, radio_metros):
    clave = f"{lat:.4f}_{lon:.4f}_{rubro}_{radio_metros}"
    return os.path.join(FIXTURE_CACHE_DIR, f"{clave}.json")


def consultar_competencia_con_fallback(lat, lon, rubro, radio_metros):
    """Intenta Overpass. Si falla, usa un cache de la misma consulta."""
    try:
        negocios = buscar_competencia(lat, lon, rubro, radio_metros)
        guardar_cache(negocios, lat, lon, rubro, radio_metros)
        return negocios, False
    except Exception as e:
        print(f"Overpass falló: {e}")
        negocios_cache = cargar_cache(lat, lon, rubro, radio_metros)
        if negocios_cache is not None:
            return negocios_cache, True
        else:
            raise RuntimeError(
                "Overpass no respondio y no hay un cache compatible para esta consulta. "
                f"Detalle: {e}"
            ) from e


def guardar_cache(resultado, lat, lon, rubro, radio_metros):
    archivo = ruta_cache(lat, lon, rubro, radio_metros)
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(archivo, "w", encoding="utf-8") as f:
        json.dump({
            "data": resultado,
            "timestamp": datetime.now().isoformat(),
            "query": {
                "lat": round(lat, 6),
                "lon": round(lon, 6),
                "rubro": rubro,
                "radio_metros": radio_metros,
            },
        }, f, ensure_ascii=False, indent=2)


def cargar_cache(lat, lon, rubro, radio_metros):
    consulta_actual = {
        "lat": round(lat, 6),
        "lon": round(lon, 6),
        "rubro": rubro,
        "radio_metros": radio_metros,
    }
    archivos = [
        (ruta_cache(lat, lon, rubro, radio_metros), True),
        (ruta_cache_demo(lat, lon, rubro, radio_metros), False),
    ]
    for archivo, requiere_query in archivos:
        if not os.path.exists(archivo):
            continue
        try:
            with open(archivo, "r", encoding="utf-8") as f:
                cached = json.load(f)
            if requiere_query and cached.get("query") != consulta_actual:
                continue
            return cached["data"]
        except (OSError, KeyError, json.JSONDecodeError):
            continue
    return None

def correr_pipeline(direccion: str, rubro: str, radio_metros: int, lat: float = None, lon: float = None) -> dict:
    validar_configuracion_places()

    if lat is not None and lon is not None:
        print(f"→ Usando coordenadas manuales: lat={lat}, lon={lon}")
    else:
        print(f"→ Geocodificando '{direccion}'...")
        lat, lon = geocodificar(direccion)
        print(f"  lat={lat}, lon={lon}")

    print(f"→ Buscando competencia de '{rubro}' en un radio de {radio_metros}m (Overpass)...")
    negocios, uso_cache = consultar_competencia_con_fallback(lat, lon, rubro, radio_metros)
    if uso_cache:
        print("  ⚠️ Overpass no respondió, usando datos cacheados")
    print(f"  Encontrados {len(negocios)} negocios")

    print("→ Enriqueciendo con ratings de Google Places...")
    negocios = enriquecer_con_ratings(negocios)

    print("→ Consultando densidad poblacional (INDEC)...")
    densidad_zona = obtener_densidad_zona(lat, lon)
    if densidad_zona is not None:
        print(f"  Densidad: {densidad_zona} hab/ha")
    else:
        print("  Sin dato INDEC disponible para este punto (se usa la fórmula de 3 variables)")

    print("→ Calculando score...")
    resultado_score = calcular_score(negocios, densidad_zona=densidad_zona)
    print(f"  Score: {resultado_score['score']}/100")

    senales = generar_senales(resultado_score["detalle"])
    if senales:
        print("  Señales detectadas:")
        for s in senales:
            print(f"    - {s}")

    print("→ Generando explicación con Gemini...")
    explicacion = generar_explicacion(direccion, rubro, resultado_score, senales=senales)

    return {
        "direccion": direccion,
        "rubro": rubro,
        "radio_metros": radio_metros,
        "lat": lat,
        "lon": lon,
        "negocios": negocios,
        "uso_cache": uso_cache,
        "score": resultado_score["score"],
        "detalle_score": resultado_score["detalle"],
        "senales": senales,
        "explicacion": explicacion,
    }


def main():
    parser = argparse.ArgumentParser(description="Ubify - MVP")
    parser.add_argument("--direccion", required=True, help="Dirección a evaluar")
    parser.add_argument(
        "--rubro",
        required=True,
        choices=list(RUBROS.keys()),
        help="Rubro del negocio",
    )
    parser.add_argument(
        "--radio",
        type=int,
        default=RADIO_DEFAULT_METROS,
        help=f"Radio de búsqueda en metros (default: {RADIO_DEFAULT_METROS})",
    )
    parser.add_argument(
        "--out",
        default="resultado.json",
        help="Archivo donde guardar el resultado en JSON (default: resultado.json)",
    )
    parser.add_argument(
        "--lat",
        type=float,
        default=None,
        help="Latitud manual (opcional). Si la pasás junto con --lon, se saltea el geocoding.",
    )
    parser.add_argument(
        "--lon",
        type=float,
        default=None,
        help="Longitud manual (opcional). Si la pasás junto con --lat, se saltea el geocoding.",
    )
    args = parser.parse_args()

    load_dotenv()  # lee GOOGLE_PLACES_API_KEY y GEMINI_API_KEY del .env

    try:
        resultado = correr_pipeline(args.direccion, args.rubro, args.radio, args.lat, args.lon)
    except Exception as e:
        print(f"\n❌ Error corriendo el pipeline: {e}", file=sys.stderr)
        sys.exit(1)

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 50)
    print(f"SCORE: {resultado['score']}/100")
    print("=" * 50)
    print(resultado["explicacion"])
    print(
        "\n⚠️  Alcance del modelo: este score evalúa condiciones de mercado y "
        "ubicación para un local chico de un solo rubro (demanda local, "
        "competencia, satisfacción de clientes, densidad poblacional). "
        "NO contempla factores macroeconómicos (crisis de consumo a nivel "
        "país), disputas societarias/de gestión, ni formatos de negocio "
        "complejos (shoppings, multimarca, grandes superficies). Es una "
        "herramienta de apoyo a la decisión, no un reemplazo del juicio "
        "del emprendedor."
    )
    print(f"\nResultado completo guardado en: {args.out}")


if __name__ == "__main__":
    main()
