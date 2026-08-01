"""
Genera un mapa HTML interactivo a partir del resultado.json que produce
main.py. Marca la ubicación buscada, el radio de búsqueda, y cada negocio
de la competencia encontrado (con su nombre, rating y reseñas en el popup).

Uso:
    python3 main.py --direccion "..." --rubro cafeteria   # genera resultado.json
    python3 mapa.py                                        # lee resultado.json, genera mapa.html
    python3 mapa.py --in backup_kiosco.json --out mapa_kiosco.html   # con otro archivo

El HTML generado es autocontenido (usa Leaflet vía CDN para el mapa base),
así que para verlo solo hay que abrirlo con doble clic — no hace falta
correr ningún servidor. Sí necesita conexión a internet en el momento de
ABRIRLO en el navegador (para cargar el mapa base de OpenStreetMap),
aunque el script que lo genera no la necesita.
"""

import argparse
import html as html_lib
import json

def _color_por_rating(rating):
    """Verde si el rating es bueno, amarillo medio, rojo bajo, gris si no hay dato."""
    if rating is None:
        return "#9CA3AF"  # gris
    if rating >= 4.2:
        return "#16A34A"  # verde
    if rating >= 3.5:
        return "#F59E0B"  # amarillo
    return "#DC2626"  # rojo


def generar_mapa(resultado: dict) -> str:
    lat = resultado["lat"]
    lon = resultado["lon"]
    radio_metros = resultado["radio_metros"]
    negocios = resultado["negocios"]
    direccion = resultado["direccion"]
    rubro = resultado["rubro"]
    score = resultado["score"]
    senales = resultado.get("senales", [])
    direccion_html = html_lib.escape(str(direccion))
    rubro_html = html_lib.escape(str(rubro).capitalize())

    marcadores_js = []
    for n in negocios:
        nombre_mostrado = n.get("nombre") or "Sin nombre"
        if nombre_mostrado == "Sin nombre":
            nombre_mostrado = "Comercio sin nombre en OSM"
        rating = n.get("rating")
        reviews = n.get("reviews", 0)
        rating_txt = f"{rating}⭐" if rating is not None else "Sin rating"
        color = _color_por_rating(rating)
        nombre_html = html_lib.escape(str(nombre_mostrado))
        rating_html = html_lib.escape(str(rating_txt))
        popup = json.dumps(f"{nombre_html}<br>{rating_html} ({reviews} reseñas)")
        marcadores_js.append(
            f"""L.circleMarker([{n['lat']}, {n['lon']}], {{
                radius: 8, color: '{color}', fillColor: '{color}', fillOpacity: 0.8, weight: 2
            }}).addTo(map).bindPopup({popup});"""
        )
    marcadores_js_str = "\n            ".join(marcadores_js)

    lista_senales_html = "".join(
        f"<li>{html_lib.escape(str(s))}</li>" for s in senales
    )
    bloque_senales = f"<ul style='margin:8px 0 0 0; padding-left:20px;'>{lista_senales_html}</ul>" if senales else ""

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<title>ZonaClara — {direccion_html}</title>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css" />
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>
<style>
  body {{ margin: 0; font-family: -apple-system, sans-serif; }}
  #panel {{
    position: absolute; top: 12px; left: 12px; z-index: 1000;
    background: white; padding: 14px 18px; border-radius: 10px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.25); max-width: 320px;
  }}
  #panel h2 {{ margin: 0 0 4px 0; font-size: 16px; }}
  #panel .score {{ font-size: 28px; font-weight: 700; color: #111827; }}
  #panel .sub {{ color: #6B7280; font-size: 13px; margin-bottom: 6px; }}
  #map {{ position: absolute; top: 0; bottom: 0; left: 0; right: 0; }}
  #leyenda {{
    position: absolute; bottom: 24px; left: 12px; z-index: 1000;
    background: white; padding: 10px 14px; border-radius: 8px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.2); font-size: 12px;
  }}
  #leyenda span {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 6px; }}
</style>
</head>
<body>

<div id="panel">
  <h2>{rubro_html} — {direccion_html}</h2>
  <div class="sub">Radio de búsqueda: {radio_metros} m · {len(negocios)} negocios encontrados</div>
  <div class="score">{score}/100</div>
  {bloque_senales}
</div>

<div id="leyenda">
  <div><span style="background:#16A34A"></span>Rating ≥ 4.2</div>
  <div><span style="background:#F59E0B"></span>Rating 3.5–4.2</div>
  <div><span style="background:#DC2626"></span>Rating &lt; 3.5</div>
  <div><span style="background:#9CA3AF"></span>Sin rating</div>
  <div><span style="background:#2563EB"></span>Ubicación buscada</div>
</div>

<div id="map"></div>

<script>
  const map = L.map('map').setView([{lat}, {lon}], 15);

  L.tileLayer('https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
    attribution: '© OpenStreetMap contributors'
  }}).addTo(map);

  // Punto buscado
  L.circleMarker([{lat}, {lon}], {{
    radius: 10, color: '#2563EB', fillColor: '#2563EB', fillOpacity: 1, weight: 3
  }}).addTo(map).bindPopup({json.dumps(f"Ubicación buscada<br>{direccion_html}")}).openPopup();

  // Radio de búsqueda
  L.circle([{lat}, {lon}], {{
    radius: {radio_metros}, color: '#2563EB', fillOpacity: 0.05, weight: 1, dashArray: '4'
  }}).addTo(map);

  // Competencia
  {marcadores_js_str}
</script>

</body>
</html>
"""
    return html


def main():
    parser = argparse.ArgumentParser(description="Generar mapa HTML a partir de un resultado.json")
    parser.add_argument("--in", dest="archivo_entrada", default="resultado.json", help="Archivo JSON de entrada (default: resultado.json)")
    parser.add_argument("--out", dest="archivo_salida", default="mapa.html", help="Archivo HTML de salida (default: mapa.html)")
    args = parser.parse_args()

    with open(args.archivo_entrada, "r", encoding="utf-8") as f:
        resultado = json.load(f)

    html = generar_mapa(resultado)

    with open(args.archivo_salida, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"Mapa generado: {args.archivo_salida}")
    print("Abrilo con doble clic (necesita internet para cargar el mapa base).")


if __name__ == "__main__":
    main()
