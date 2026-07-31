"""
ZonaClara / UbicaIA — boceto de MVP para el hackathon.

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
import json
import sys

from dotenv import load_dotenv

from config import RADIO_DEFAULT_METROS, RUBROS
from geocode import geocodificar
from overpass_client import buscar_competencia
from places_client import enriquecer_con_ratings
from score import calcular_score
from gemini_client import generar_explicacion


def correr_pipeline(direccion: str, rubro: str, radio_metros: int, lat: float = None, lon: float = None) -> dict:
    if lat is not None and lon is not None:
        print(f"→ Usando coordenadas manuales: lat={lat}, lon={lon}")
    else:
        print(f"→ Geocodificando '{direccion}'...")
        lat, lon = geocodificar(direccion)
        print(f"  lat={lat}, lon={lon}")

    print(f"→ Buscando competencia de '{rubro}' en un radio de {radio_metros}m (Overpass)...")
    negocios = buscar_competencia(lat, lon, rubro, radio_metros)
    print(f"  Encontrados {len(negocios)} negocios")

    print("→ Enriqueciendo con ratings de Google Places...")
    negocios = enriquecer_con_ratings(negocios)

    print("→ Calculando score...")
    resultado_score = calcular_score(negocios)
    print(f"  Score: {resultado_score['score']}/100")

    print("→ Generando explicación con Gemini...")
    explicacion = generar_explicacion(direccion, rubro, resultado_score)

    return {
        "direccion": direccion,
        "rubro": rubro,
        "radio_metros": radio_metros,
        "lat": lat,
        "lon": lon,
        "negocios": negocios,
        "score": resultado_score["score"],
        "detalle_score": resultado_score["detalle"],
        "explicacion": explicacion,
    }


def main():
    parser = argparse.ArgumentParser(description="ZonaClara - MVP")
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
    print(f"\nResultado completo guardado en: {args.out}")


if __name__ == "__main__":
    main()
