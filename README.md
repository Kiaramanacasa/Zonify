# ZonaClara

## Setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# completar .env con claves rotadas de Google Places y Gemini
```

Nunca confirmes `.env` ni claves reales en Git.

## Dashboard

```bash
streamlit run app.py
```

El acceso actual es solo una entrada de demostracion. Dentro del dashboard, el
asistente normaliza y valida la direccion, recopila rubro y radio y ofrece
respuestas rapidas. El analisis comienza unicamente cuando el usuario envia
`Confirmar y comenzar` desde el propio chat.

## CLI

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
| `score.py` | Calcula el indice heuristico sin llamar APIs |
| `assistant.py` | Prepara solicitudes y responde sobre un analisis existente |
| `gemini_client.py` | Integra el SDK `google-genai` con fallback explicativo |
| `main.py` | Orquesta todo el flujo, es lo que corrés en la demo |
| `config.py` | Mapeo de rubros y parámetros de normalización del score |
| `app.py` | Acceso demo, agente conversacional y dashboard Streamlit |

## Antes de la demo (checklist del propio PDF)

- [ ] Probar el flujo completo con 2-3 direcciones reales de Rosario y
      guardar los `resultado.json` como backup, por si Overpass o Google
      Places fallan en vivo.
- [ ] Explicar que el indice usa proxies y no predice rentabilidad.
- [ ] Tener lista la respuesta a "¿esto no existe ya?".
- [ ] Revisar que la GOOGLE_PLACES_API_KEY tenga la alerta de $1 puesta
      (ya la tenés, según lo que charlamos).

## Alcance del indice

Con densidad disponible, el indice combina demanda por resenas, saturacion,
oportunidad por rating y densidad residencial con pesos 35/35/15/15. Los topes
y pesos no estan calibrados contra ventas o rentabilidad. El resultado ayuda a
priorizar un relevamiento adicional; no representa probabilidad de exito.
