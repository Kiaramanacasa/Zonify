"""
Le pasa el score + los datos crudos a Gemini para que genere una
explicación en lenguaje simple de por qué conviene o no abrir en esa zona.

Usa el SDK oficial (pip install google-generativeai). El modelo se puede
cambiar por variable de entorno sin tocar código, por si cambia el nombre
del modelo disponible en la free tier el día de la demo.
"""

import os
import google.generativeai as genai

MODELO_DEFAULT = "gemini-flash-latest"


def _configurar():
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Falta GEMINI_API_KEY en las variables de entorno. Revisá tu archivo .env"
        )
    genai.configure(api_key=api_key)


def generar_explicacion(direccion: str, rubro: str, resultado_score: dict) -> str:
    """
    resultado_score es el dict que devuelve score.calcular_score()
    """
    _configurar()

    modelo_nombre = os.environ.get("GEMINI_MODEL", MODELO_DEFAULT)
    modelo = genai.GenerativeModel(modelo_nombre)

    detalle = resultado_score["detalle"]

    prompt = f"""
Sos un asistente que le explica a un dueño de pyme, en lenguaje simple y
sin tecnicismos, si conviene abrir un negocio en una zona.

Datos:
- Dirección: {direccion}
- Rubro: {rubro}
- Score final (0 a 100, más alto = más conviene): {resultado_score['score']}
- Cantidad de negocios del mismo rubro en la zona: {detalle['cantidad_negocios']}
- Total de reseñas de esos negocios (proxy de demanda): {detalle['total_reviews']}
- Rating promedio de la competencia: {detalle['rating_promedio']}

Escribí 3 a 5 oraciones explicando:
1. Si conviene o no abrir ahí, en base al score.
2. Por qué (mencionando demanda, saturación y qué tan bien atendida
   está hoy la competencia).
3. Una recomendación concreta y accionable.

No repitas los números tal cual, tradúcilos a lenguaje natural.
"""

    respuesta = modelo.generate_content(prompt)
    return respuesta.text


def listar_modelos_disponibles():
    """
    Función de diagnóstico: imprime los modelos que tu API key puede usar
    ahora mismo con generateContent. Útil porque Google va discontinuando
    nombres de modelos con frecuencia.
    """
    _configurar()
    for m in genai.list_models():
        if "generateContent" in m.supported_generation_methods:
            print(m.name)


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()

    import sys
    if "--listar-modelos" in sys.argv:
        listar_modelos_disponibles()
        sys.exit(0)

    # Prueba rápida manual (requiere GEMINI_API_KEY seteada)
    ejemplo_resultado = {
        "score": 68.5,
        "detalle": {
            "cantidad_negocios": 4,
            "total_reviews": 210,
            "rating_promedio": 3.8,
            "demanda_normalizada": 0.42,
            "saturacion_normalizada": 0.27,
            "oportunidad_por_insatisfaccion": 0.24,
        },
    }
    print(generar_explicacion("Córdoba 1500, Rosario", "cafeteria", ejemplo_resultado))
