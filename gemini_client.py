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


def generar_explicacion(direccion: str, rubro: str, resultado_score: dict, senales: list[str] = None) -> str:
    """
    resultado_score es el dict que devuelve score.calcular_score()
    senales es la lista opcional que devuelve score.generar_senales()

    Si Gemini falla por cualquier motivo, devuelve un texto genérico
    en vez de lanzar una excepción (para no tirar abajo todo el análisis).
    """
    try:
        _configurar()

        modelo_nombre = os.environ.get("GEMINI_MODEL", MODELO_DEFAULT)
        modelo = genai.GenerativeModel(modelo_nombre)

        detalle = resultado_score["detalle"]

        linea_densidad = ""
        if detalle.get("usa_dato_indec"):
            linea_densidad = f"- Densidad poblacional real de la zona (INDEC 2022): {detalle['densidad_zona_hab_ha']} habitantes por hectárea\n"

        linea_senales = ""
        if senales:
            lista_senales = "\n".join(f"  * {s}" for s in senales)
            linea_senales = f"\nSeñales detectadas por el sistema:\n{lista_senales}\n"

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
{linea_densidad}{linea_senales}
Escribí 3 a 5 oraciones explicando:
1. Si conviene o no abrir ahí, en base al score y las señales detectadas.
2. Por qué (mencionando demanda, saturación y qué tan bien atendida
   está hoy la competencia{", y el nivel de movimiento de gente en la zona según la densidad poblacional" if linea_densidad else ""}).
3. Una recomendación concreta y accionable.

No repitas los números tal cual, tradúcilos a lenguaje natural. No uses
frases como "riesgo de fracaso" — hablá de "señales de mercado exigente"
o similar, sin prometer certeza sobre el éxito o fracaso del negocio.
"""

        respuesta = modelo.generate_content(prompt)
        return respuesta.text

    except Exception as e:
        print(f"⚠️ Gemini falló, usando explicación genérica: {e}")
        return (
            f"No pudimos generar una explicación personalizada en este momento, "
            f"pero el score de {resultado_score['score']}/100 para '{rubro}' en "
            f"'{direccion}' ya refleja el análisis de competencia, reseñas y "
            f"densidad poblacional de la zona."
        )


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
