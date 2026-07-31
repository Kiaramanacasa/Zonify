# ZonaClara / UbicaIA — boceto MVP

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# completar .env con tus API keys reales
```

## Uso

```bash
python main.py --direccion "Córdoba 1500, Rosario, Argentina" --rubro cafeteria
```

Rubros disponibles ahora mismo (están en `config.py`, sumá los que te falten):
`cafeteria`, `kiosco`, `farmacia`, `restaurante`, `peluqueria`, `ropa`, `panaderia`, `gimnasio`.

Parámetros opcionales:
- `--radio 800` (metros, default 500)
- `--out resultado.json` (dónde guardar el JSON completo)

## Qué hace cada archivo

| Archivo | Rol |
|---|---|
| `geocode.py` | Dirección → (lat, lon) con Nominatim (OSM, gratis) |
| `overpass_client.py` | Trae competencia existente desde OpenStreetMap |
| `places_client.py` | Enriquece cada negocio con rating/reseñas de Google Places |
| `score.py` | Calcula el score con la fórmula 40/40/20, sin llamar APIs |
| `gemini_client.py` | Traduce el score a explicación en lenguaje simple |
| `main.py` | Orquesta todo el flujo, es lo que corrés en la demo |
| `config.py` | Mapeo de rubros y parámetros de normalización del score |

## Antes de la demo (checklist del propio PDF)

- [ ] Probar el flujo completo con 2-3 direcciones reales de Rosario y
      guardar los `resultado.json` como backup, por si Overpass o Google
      Places fallan en vivo.
- [ ] Tener memorizada la explicación de por qué los pesos son 40/40/20.
- [ ] Tener lista la respuesta a "¿esto no existe ya?".
- [ ] Revisar que la GOOGLE_PLACES_API_KEY tenga la alerta de $1 puesta
      (ya la tenés, según lo que charlamos).

## Próximos pasos (no bloqueantes para el MVP)

- Sumar la variable de poder adquisitivo con datos del Censo INDEC por
  radio censal (4ta variable mencionada en el PDF, "si da el tiempo").
- Calibrar `DEMANDA_CAP_RESENAS` y `SATURACION_CAP_NEGOCIOS` en `config.py`
  con datos reales de Rosario — ahora mismo son valores de arranque
  razonables, no calibrados.
- Armar la visualización del mapa con la competencia marcada (el JSON de
  salida ya trae lat/lon de cada negocio, listo para pintar en un mapa).
