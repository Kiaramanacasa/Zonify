"""Cliente de Gemini para explicaciones y conversaciones de ZonaClara."""

import os

from google import genai
from google.genai import types


MODELO_DEFAULT = "gemini-3.5-flash"


def gemini_configurado() -> bool:
    return bool(os.environ.get("GEMINI_API_KEY"))


def obtener_modelo() -> str:
    return os.environ.get("GEMINI_MODEL", MODELO_DEFAULT)


def crear_cliente() -> genai.Client:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Falta GEMINI_API_KEY en las variables de entorno. Revisa tu archivo .env"
        )
    return genai.Client(api_key=api_key)


def generar_explicacion(
    direccion: str,
    rubro: str,
    resultado_score: dict,
    senales: list[str] | None = None,
) -> str:
    """Explica un score ya calculado sin modificar sus datos ni conclusiones."""
    detalle = resultado_score["detalle"]
    densidad = detalle.get("densidad_zona_hab_ha")
    datos = {
        "direccion": direccion,
        "rubro": rubro,
        "indice_heuristico": resultado_score["score"],
        "cantidad_competidores": detalle["cantidad_negocios"],
        "total_resenas": detalle["total_reviews"],
        "rating_promedio": detalle["rating_promedio"],
        "densidad_residencial_hab_ha": densidad,
        "senales": senales or [],
    }

    try:
        with crear_cliente() as cliente:
            respuesta = cliente.models.generate_content(
                model=obtener_modelo(),
                contents=str(datos),
                config=types.GenerateContentConfig(
                    system_instruction=(
                        "Sos el asistente explicativo de ZonaClara. Explica en espanol "
                        "simple las senales observadas en 3 a 5 oraciones. El indice es "
                        "heuristico: no afirmes que una ubicacion conviene, no predigas "
                        "rentabilidad y no inventes datos. Distingui densidad residencial "
                        "de transito peatonal. Cerra con un aspecto concreto que el usuario "
                        "deberia relevar presencialmente."
                    ),
                    temperature=0.2,
                    max_output_tokens=700,
                    thinking_config=types.ThinkingConfig(thinking_budget=0),
                ),
            )
        if not respuesta.text:
            raise RuntimeError("Gemini devolvio una respuesta vacia")
        return respuesta.text
    except Exception as error:
        print(f"Gemini fallo, usando explicacion generica: {error}")
        componentes = "competencia y actividad digital"
        if densidad is not None:
            componentes += ", junto con densidad residencial"
        return (
            f"El indice heuristico es {resultado_score['score']}/100 para "
            f"{rubro} en {direccion}. Resume senales de {componentes}. "
            "Usalo para priorizar un relevamiento presencial, no como una "
            "prediccion de rentabilidad."
        )


def listar_modelos_disponibles():
    with crear_cliente() as cliente:
        for modelo in cliente.models.list():
            print(modelo.name)


if __name__ == "__main__":
    import sys

    from dotenv import load_dotenv

    load_dotenv()
    if "--listar-modelos" in sys.argv:
        listar_modelos_disponibles()
