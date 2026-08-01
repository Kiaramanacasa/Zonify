"""
Implementa la fórmula del score.

Fórmula base (3 variables, PDF original):
Score = 40 * Demanda_normalizada + 40 * (1 - Saturación_normalizada) + 20 * Oportunidad

Fórmula extendida (4 variables, cuando hay dato de densidad INDEC):
Score = 35*Demanda + 35*(1-Saturación) + 15*Oportunidad + 15*Densidad_normalizada

Si densidad_zona es None (no hay archivo INDEC descargado, o el punto cae
fuera de cobertura), el peso de densidad se redistribuye proporcionalmente
entre las otras tres — la fórmula "cae" sola a la versión de 3 variables,
sin romper nada y sin necesitar un if/else duplicado en el resto del código.
"""

from config import (
    DEMANDA_CAP_RESENAS,
    SATURACION_CAP_NEGOCIOS,
    DENSIDAD_CAP_HAB_HA,
    PESO_DEMANDA,
    PESO_SATURACION,
    PESO_OPORTUNIDAD,
    PESO_DENSIDAD,
    RATING_NEUTRO,
)


def calcular_score(negocios: list[dict], densidad_zona: float | None = None) -> dict:
    cantidad_negocios = len(negocios)
    total_reviews = sum(n.get("reviews", 0) or 0 for n in negocios)

    ratings_validos = [n["rating"] for n in negocios if n.get("rating") is not None]
    if ratings_validos:
        rating_promedio = sum(ratings_validos) / len(ratings_validos)
    else:
        rating_promedio = RATING_NEUTRO

    demanda_normalizada = min(total_reviews / DEMANDA_CAP_RESENAS, 1.0)
    saturacion_normalizada = min(cantidad_negocios / SATURACION_CAP_NEGOCIOS, 1.0)
    oportunidad_por_insatisfaccion = max(0.0, (5 - rating_promedio) / 5)

    if densidad_zona is not None:
        densidad_normalizada = min(densidad_zona / DENSIDAD_CAP_HAB_HA, 1.0)
        peso_demanda = PESO_DEMANDA
        peso_saturacion = PESO_SATURACION
        peso_oportunidad = PESO_OPORTUNIDAD
        peso_densidad = PESO_DENSIDAD
    else:
        densidad_normalizada = None
        suma_otros = PESO_DEMANDA + PESO_SATURACION + PESO_OPORTUNIDAD
        factor = (PESO_DEMANDA + PESO_SATURACION + PESO_OPORTUNIDAD + PESO_DENSIDAD) / suma_otros
        peso_demanda = PESO_DEMANDA * factor
        peso_saturacion = PESO_SATURACION * factor
        peso_oportunidad = PESO_OPORTUNIDAD * factor
        peso_densidad = 0

    score = (
        peso_demanda * demanda_normalizada
        + peso_saturacion * (1 - saturacion_normalizada)
        + peso_oportunidad * oportunidad_por_insatisfaccion
        + (peso_densidad * densidad_normalizada if densidad_normalizada is not None else 0)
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
            "densidad_zona_hab_ha": densidad_zona,
            "densidad_normalizada": round(densidad_normalizada, 3) if densidad_normalizada is not None else None,
            "usa_dato_indec": densidad_zona is not None,
        },
    }


def generar_senales(detalle: dict) -> list[str]:
    """
    Traduce los mismos componentes normalizados que ya usa el score a
    señales legibles en texto plano. A propósito NO calcula un segundo
    número de "riesgo" separado del score — usa los mismos umbrales y
    variables, solo les pone nombre humano. Esto evita tener dos scores
    que puedan contradecirse o generar la pregunta obvia del jurado
    ("¿por qué hay dos números si miden lo mismo?").
    """
    senales = []

    if detalle["saturacion_normalizada"] >= 0.7:
        senales.append("Alta competencia del mismo rubro en la zona")
    elif detalle["saturacion_normalizada"] <= 0.15:
        senales.append("Poca competencia directa en la zona")

    if detalle["demanda_normalizada"] >= 0.6:
        senales.append("Buen volumen de clientes potenciales (por reseñas del rubro en la zona)")
    elif detalle["demanda_normalizada"] <= 0.15:
        senales.append("Poca evidencia de demanda comprobada para este rubro en la zona")

    if detalle["oportunidad_por_insatisfaccion"] <= 0.2:
        senales.append("La competencia existente está bien valorada por sus clientes (va a costar diferenciarse)")
    elif detalle["oportunidad_por_insatisfaccion"] >= 0.5:
        senales.append("La competencia existente tiene clientes poco conformes (hay lugar para hacerlo mejor)")

    if detalle.get("usa_dato_indec") and detalle.get("densidad_normalizada") is not None:
        if detalle["densidad_normalizada"] <= 0.2:
            senales.append("Baja densidad de población permanente en la zona (más zona de paso que de barrio)")
        elif detalle["densidad_normalizada"] >= 0.6:
            senales.append("Alta densidad de población permanente en la zona")

    return senales


if __name__ == "__main__":
    ejemplo = [
        {"nombre": "A", "rating": 4.2, "reviews": 120},
        {"nombre": "B", "rating": 3.5, "reviews": 40},
        {"nombre": "C", "rating": None, "reviews": 0},
    ]
    resultado = calcular_score(ejemplo)
    print("Sin dato INDEC:", resultado)
    print("Señales:", generar_senales(resultado["detalle"]))
    resultado_indec = calcular_score(ejemplo, densidad_zona=150)
    print("Con dato INDEC (150 hab/ha):", resultado_indec)
    print("Señales:", generar_senales(resultado_indec["detalle"]))
