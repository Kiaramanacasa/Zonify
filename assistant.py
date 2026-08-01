"""Asistente conversacional acotado para preparar y explicar analisis."""

import json
import unicodedata
from typing import Any

from google.genai import types
from pydantic import BaseModel, Field
from requests import RequestException

from config import RUBROS
from gemini_client import crear_cliente, gemini_configurado, obtener_modelo
from geocode import geocodificar, normalizar_direccion_rosario


RADIOS_PERMITIDOS = (300, 500, 800, 1000)
MAX_MENSAJES_CONTEXTO = 8


class ExtraccionSolicitud(BaseModel):
    respuesta: str = Field(description="Respuesta breve para el usuario")
    direccion: str | None = Field(
        default=None,
        description="Direccion mencionada explicitamente, incluyendo ciudad si aparece",
    )
    rubro: str | None = Field(
        default=None,
        description=f"Uno de estos rubros: {', '.join(RUBROS.keys())}",
    )
    radio_metros: int | None = Field(
        default=None,
        description=f"Uno de estos radios: {RADIOS_PERMITIDOS}",
    )


class RespuestaAnalisis(BaseModel):
    respuesta: str = Field(description="Respuesta concisa basada solo en el analisis")
    evidencia: list[str] = Field(
        default_factory=list,
        description="Campos concretos del analisis usados para responder",
    )
    limitacion: str | None = Field(
        default=None,
        description="Limite relevante de los datos para esta respuesta",
    )


def _sin_acentos(valor: str) -> str:
    normalizado = unicodedata.normalize("NFKD", valor)
    return "".join(caracter for caracter in normalizado if not unicodedata.combining(caracter))


def _normalizar_rubro(valor: str | None) -> str | None:
    if not valor:
        return None
    normalizado = _sin_acentos(valor).lower().strip()
    alias = {
        "cafe": "cafeteria",
        "cafeteria": "cafeteria",
        "quiosco": "kiosco",
        "kiosco": "kiosco",
        "farmacia": "farmacia",
        "restaurante": "restaurante",
        "restaurant": "restaurante",
        "peluqueria": "peluqueria",
        "ropa": "ropa",
        "tienda de ropa": "ropa",
        "panaderia": "panaderia",
        "gimnasio": "gimnasio",
        "gym": "gimnasio",
    }
    rubro = alias.get(normalizado, normalizado)
    return rubro if rubro in RUBROS else None


def _campos_faltantes(borrador: dict[str, Any]) -> list[str]:
    faltantes = []
    direccion = borrador.get("direccion")
    if not direccion:
        faltantes.append("direccion")
    elif borrador.get("lat") is None or borrador.get("lon") is None:
        faltantes.append("direccion precisa")
    if borrador.get("rubro") not in RUBROS:
        faltantes.append("rubro")
    if borrador.get("radio_metros") not in RADIOS_PERMITIDOS:
        faltantes.append("radio de busqueda")
    return faltantes


def procesar_mensaje_preparacion(
    mensaje: str,
    borrador_actual: dict[str, Any],
    historial: list[dict[str, str]],
) -> dict[str, Any]:
    if not gemini_configurado():
        raise RuntimeError("El asistente no esta disponible porque falta GEMINI_API_KEY")

    contexto = {
        "borrador_actual": borrador_actual,
        "historial_reciente": historial[-MAX_MENSAJES_CONTEXTO:],
        "nuevo_mensaje": mensaje,
    }
    with crear_cliente() as cliente:
        respuesta = cliente.models.generate_content(
            model=obtener_modelo(),
            contents=json.dumps(contexto, ensure_ascii=False),
            config=types.GenerateContentConfig(
                system_instruction=(
                    "Sos el asistente de preparacion de ZonaClara. Reuni solamente "
                    "direccion dentro de Rosario, rubro y radio. No ejecutes analisis, "
                    "no recomiendes ubicaciones y no inventes valores. Extrae solo datos "
                    "que el usuario haya dicho. Si falta algo, pregunta una sola cosa por "
                    "vez. Radios permitidos: 300, 500, 800 o 1000 metros. Rubros "
                    f"permitidos: {', '.join(RUBROS.keys())}."
                ),
                response_mime_type="application/json",
                response_schema=ExtraccionSolicitud,
                temperature=0.1,
                max_output_tokens=700,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            ),
        )

    extraccion = respuesta.parsed
    if isinstance(extraccion, dict):
        extraccion = ExtraccionSolicitud.model_validate(extraccion)
    elif not isinstance(extraccion, ExtraccionSolicitud):
        extraccion = ExtraccionSolicitud.model_validate_json(respuesta.text or "{}")

    borrador = dict(borrador_actual)
    error_direccion = None
    if extraccion.direccion:
        direccion = normalizar_direccion_rosario(extraccion.direccion.strip()[:180])
        if len(direccion) >= 6:
            try:
                lat, lon = geocodificar(direccion)
            except (ValueError, RequestException) as error:
                error_direccion = str(error)
                borrador.pop("direccion", None)
                borrador.pop("lat", None)
                borrador.pop("lon", None)
            else:
                borrador["direccion"] = direccion
                borrador["lat"] = lat
                borrador["lon"] = lon
    rubro = _normalizar_rubro(extraccion.rubro)
    if rubro:
        borrador["rubro"] = rubro
    if extraccion.radio_metros in RADIOS_PERMITIDOS:
        borrador["radio_metros"] = extraccion.radio_metros

    faltantes = _campos_faltantes(borrador)
    listo = not faltantes
    if listo:
        texto = (
            f"Entendi: {borrador['rubro'].capitalize()} en "
            f"{borrador['direccion']}, con un radio de "
            f"{borrador['radio_metros']} metros. Escribi o selecciona "
            "'Confirmar y comenzar' para consultar las fuentes."
        )
    elif error_direccion:
        texto = (
            "No pude ubicar esa direccion con suficiente precision. Proba con "
            "calle y altura, por ejemplo: San Martin 800."
        )
    else:
        texto = extraccion.respuesta.strip() or f"Falta completar: {faltantes[0]}."

    return {
        "respuesta": texto,
        "borrador": borrador,
        "campos_faltantes": faltantes,
        "listo_para_confirmar": listo,
    }


def responder_sobre_analisis(
    mensaje: str,
    resultado: dict[str, Any],
    historial: list[dict[str, str]],
) -> dict[str, Any]:
    if not gemini_configurado():
        raise RuntimeError("El asistente no esta disponible porque falta GEMINI_API_KEY")

    negocios = resultado.get("negocios", [])
    analisis_acotado = {
        "direccion": resultado.get("direccion"),
        "rubro": resultado.get("rubro"),
        "radio_metros": resultado.get("radio_metros"),
        "score": resultado.get("score"),
        "detalle_score": resultado.get("detalle_score", {}),
        "senales": resultado.get("senales", []),
        "uso_cache": resultado.get("uso_cache", False),
        "competidores": [
            {
                "nombre": negocio.get("nombre"),
                "rating": negocio.get("rating"),
                "reviews": negocio.get("reviews", 0),
            }
            for negocio in negocios[:30]
        ],
        "competidores_omitidos": max(0, len(negocios) - 30),
    }
    contexto = {
        "analisis": analisis_acotado,
        "historial_reciente": historial[-MAX_MENSAJES_CONTEXTO:],
        "pregunta": mensaje,
    }
    with crear_cliente() as cliente:
        respuesta = cliente.models.generate_content(
            model=obtener_modelo(),
            contents=json.dumps(contexto, ensure_ascii=False),
            config=types.GenerateContentConfig(
                system_instruction=(
                    "Sos el asistente de resultados de ZonaClara. Responde solamente con "
                    "datos presentes en el analisis recibido. Explica score, senales, "
                    "fuentes y limites. No recalcules el score, no inventes datos, no "
                    "predigas rentabilidad y no recomiendes invertir. Si el analisis no "
                    "permite responder, decilo claramente."
                ),
                response_mime_type="application/json",
                response_schema=RespuestaAnalisis,
                temperature=0.2,
                max_output_tokens=800,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            ),
        )

    contenido = respuesta.parsed
    if isinstance(contenido, dict):
        contenido = RespuestaAnalisis.model_validate(contenido)
    elif not isinstance(contenido, RespuestaAnalisis):
        contenido = RespuestaAnalisis.model_validate_json(respuesta.text or "{}")
    return contenido.model_dump()
