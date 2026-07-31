"""
Implementa la fórmula del score tal como está definida en el PDF:

Score (0 a 100) =
    40 * Demanda_normalizada
  + 40 * (1 - Saturación_normalizada)
  + 20 * Oportunidad_por_insatisfaccion

Esta función es pura (no llama a ninguna API) para que sea fácil de
testear y de explicarle al jurado sin depender de conexión.
"""

from config import (
    DEMANDA_CAP_RESENAS,
    SATURACION_CAP_NEGOCIOS,
    PESO_DEMANDA,
    PESO_SATURACION,
    PESO_OPORTUNIDAD,
    RATING_NEUTRO,
)


def calcular_score(negocios: list[dict]) -> dict:
    """
    Recibe la lista de negocios ya enriquecida con "rating" y "reviews"
    (ver places_client.enriquecer_con_ratings) y devuelve un dict con
    el score final y el detalle de cada componente, para poder mostrarlo
    y explicarlo en la demo.
    """
    cantidad_negocios = len(negocios)
    total_reviews = sum(n.get("reviews", 0) or 0 for n in negocios)

    ratings_validos = [n["rating"] for n in negocios if n.get("rating") is not None]
    if ratings_validos:
        rating_promedio = sum(ratings_validos) / len(ratings_validos)
    else:
        # Sin datos de rating en la zona: usamos un valor neutro
        rating_promedio = RATING_NEUTRO

    # --- Normalización de cada componente a [0, 1] ---
    demanda_normalizada = min(total_reviews / DEMANDA_CAP_RESENAS, 1.0)
    saturacion_normalizada = min(cantidad_negocios / SATURACION_CAP_NEGOCIOS, 1.0)
    oportunidad_por_insatisfaccion = max(0.0, (5 - rating_promedio) / 5)

    score = (
        PESO_DEMANDA * demanda_normalizada
        + PESO_SATURACION * (1 - saturacion_normalizada)
        + PESO_OPORTUNIDAD * oportunidad_por_insatisfaccion
    )
    score = round(min(max(score, 0), 100), 1)

    return {
        "score": score,
        "detalle": {
            "cantidad_negocios": cantidad_negocios,
            "total_reviews": total_reviews,
            "rating_promedio": round(rating_promedio, 2),
            "demanda_normalizada": round(demanda_normalizada, 3),
            "saturacion_normalizada": round(saturacion_normalizada, 3),
            "oportunidad_por_insatisfaccion": round(oportunidad_por_insatisfaccion, 3),
        },
    }


if __name__ == "__main__":
    # Prueba rápida manual con datos inventados
    ejemplo = [
        {"nombre": "A", "rating": 4.2, "reviews": 120},
        {"nombre": "B", "rating": 3.5, "reviews": 40},
        {"nombre": "C", "rating": None, "reviews": 0},
    ]
    print(calcular_score(ejemplo))
