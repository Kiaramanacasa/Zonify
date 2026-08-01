import os
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from mapa import generar_mapa


RESULTADO_DEMO = {
    "direccion": "San Martin 800, Rosario",
    "rubro": "cafeteria",
    "radio_metros": 500,
    "lat": -32.95,
    "lon": -60.64,
    "negocios": [
        {
            "nombre": "Cafe Demo",
            "lat": -32.951,
            "lon": -60.641,
            "rating": 4.2,
            "reviews": 80,
        }
    ],
    "uso_cache": False,
    "score": 62.5,
    "detalle_score": {
        "cantidad_negocios": 1,
        "total_reviews": 80,
        "rating_promedio": 4.2,
        "densidad_zona_hab_ha": 120.0,
        "usa_dato_indec": True,
    },
    "senales": ["Poca competencia directa en la zona"],
    "explicacion": "Resultado explicativo.",
}


def buscar_boton(app, etiqueta):
    return next(boton for boton in app.button if boton.label == etiqueta)


def ingresar_dashboard(app):
    app.text_input[0].set_value("demo@zonaclara.test")
    buscar_boton(app, "Ingresar al dashboard").click().run(timeout=20)


class FlujoDashboardTest(unittest.TestCase):
    def test_acceso_llega_al_formulario(self):
        app = AppTest.from_file("app.py").run(timeout=20)

        ingresar_dashboard(app)

        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.title[0].value, "Evalua una ubicacion comercial")
        self.assertFalse(app.chat_input[0].disabled)
        self.assertIn("San Martin 800", [boton.label for boton in app.button])

    def test_confirmacion_ejecucion_y_resultado(self):
        turno = {
            "respuesta": "Datos listos para confirmar.",
            "borrador": {
                "direccion": "San Martin 800, Rosario",
                "rubro": "cafeteria",
                "radio_metros": 500,
                "lat": -32.95,
                "lon": -60.64,
            },
            "campos_faltantes": [],
            "listo_para_confirmar": True,
        }
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test"}),
            patch("assistant.procesar_mensaje_preparacion", return_value=turno),
            patch("main.correr_pipeline", return_value=RESULTADO_DEMO),
        ):
            app = AppTest.from_file("app.py").run(timeout=20)
            ingresar_dashboard(app)
            app.chat_input[0].set_value(
                "Quiero una cafeteria en San Martin 800 a 500 metros"
            ).run(timeout=20)
            buscar_boton(app, "Confirmar y comenzar").click().run(timeout=20)

        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.title[0].value, "San Martin 800, Rosario")
        metricas = {metrica.label: metrica.value for metrica in app.metric}
        self.assertEqual(metricas["OpenStreetMap"], "Consulta actual")
        self.assertEqual(metricas["Indice heuristico"], "62.5/100")

    def test_chat_prepara_tarjeta_de_confirmacion(self):
        turno = {
            "respuesta": "Ya tengo los tres datos.",
            "borrador": {
                "direccion": "San Martin 800, Rosario",
                "rubro": "cafeteria",
                "radio_metros": 500,
                "lat": -32.95,
                "lon": -60.64,
            },
            "campos_faltantes": [],
            "listo_para_confirmar": True,
        }
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test"}),
            patch("assistant.procesar_mensaje_preparacion", return_value=turno),
        ):
            app = AppTest.from_file("app.py").run(timeout=20)
            ingresar_dashboard(app)
            app.chat_input[0].set_value(
                "Quiero evaluar una cafeteria en San Martin 800, Rosario"
            ).run(timeout=20)

        self.assertEqual(len(app.exception), 0)
        self.assertIsNotNone(buscar_boton(app, "Confirmar y comenzar"))


class MapaSeguroTest(unittest.TestCase):
    def test_escapa_contenido_no_confiable(self):
        resultado = {
            **RESULTADO_DEMO,
            "direccion": "<script>alert(1)</script>",
            "rubro": "cafe<img>",
            "senales": ["<b>senal</b>"],
            "negocios": [
                {
                    "nombre": "<img src=x onerror=alert(1)>",
                    "lat": -32.951,
                    "lon": -60.641,
                    "rating": 4.2,
                    "reviews": 80,
                }
            ],
        }

        contenido = generar_mapa(resultado)

        self.assertNotIn("<title>ZonaClara — <script>", contenido)
        self.assertNotIn("<li><b>senal</b></li>", contenido)
        self.assertNotIn("<img src=x onerror=alert(1)>", contenido)


if __name__ == "__main__":
    unittest.main()
