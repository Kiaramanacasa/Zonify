import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from assistant import ExtraccionSolicitud, procesar_mensaje_preparacion


def cliente_con_extraccion(extraccion):
    cliente = MagicMock()
    cliente.__enter__.return_value = cliente
    cliente.models.generate_content.return_value = SimpleNamespace(
        parsed=extraccion,
        text=None,
    )
    return cliente


class PreparacionConversacionalTest(unittest.TestCase):
    def test_completa_solicitud_valida(self):
        extraccion = ExtraccionSolicitud(
            respuesta="Listo.",
            direccion="San Martin 800, Rosario",
            rubro="cafeteria",
            radio_metros=500,
        )
        with (
            patch("assistant.gemini_configurado", return_value=True),
            patch("assistant.crear_cliente", return_value=cliente_con_extraccion(extraccion)),
            patch("assistant.geocodificar", return_value=(-32.95, -60.64)),
        ):
            turno = procesar_mensaje_preparacion(
                "Quiero analizar una cafeteria en San Martin 800, Rosario a 500 metros",
                {},
                [],
            )

        self.assertTrue(turno["listo_para_confirmar"])
        self.assertEqual(turno["borrador"]["rubro"], "cafeteria")
        self.assertEqual(turno["campos_faltantes"], [])

    def test_infiere_rosario_y_normaliza_altura(self):
        extraccion = ExtraccionSolicitud(
            respuesta="Direccion encontrada.",
            direccion="San Martin al 800",
            rubro="farmacia",
            radio_metros=300,
        )
        with (
            patch("assistant.gemini_configurado", return_value=True),
            patch("assistant.crear_cliente", return_value=cliente_con_extraccion(extraccion)),
            patch("assistant.geocodificar", return_value=(-32.95, -60.64)),
        ):
            turno = procesar_mensaje_preparacion(
                "San Martin al 800, farmacia, 300 metros",
                {},
                [],
            )

        self.assertTrue(turno["listo_para_confirmar"])
        self.assertEqual(turno["borrador"]["direccion"], "San Martin 800, Rosario")

    def test_pide_mas_precision_si_no_geocodifica(self):
        extraccion = ExtraccionSolicitud(
            respuesta="Buscando.",
            direccion="por el centro",
            rubro="farmacia",
            radio_metros=300,
        )
        with (
            patch("assistant.gemini_configurado", return_value=True),
            patch("assistant.crear_cliente", return_value=cliente_con_extraccion(extraccion)),
            patch("assistant.geocodificar", side_effect=ValueError("sin resultados")),
        ):
            turno = procesar_mensaje_preparacion("por el centro", {}, [])

        self.assertFalse(turno["listo_para_confirmar"])
        self.assertIn("calle y altura", turno["respuesta"])

    def test_descarta_rubro_y_radio_fuera_de_catalogo(self):
        extraccion = ExtraccionSolicitud(
            respuesta="Necesito otro rubro y radio.",
            direccion="San Martin 800, Rosario",
            rubro="ferreteria",
            radio_metros=2500,
        )
        with (
            patch("assistant.gemini_configurado", return_value=True),
            patch("assistant.crear_cliente", return_value=cliente_con_extraccion(extraccion)),
            patch("assistant.geocodificar", return_value=(-32.95, -60.64)),
        ):
            turno = procesar_mensaje_preparacion("Ferreteria a 2500 metros", {}, [])

        self.assertFalse(turno["listo_para_confirmar"])
        self.assertNotIn("rubro", turno["borrador"])
        self.assertNotIn("radio_metros", turno["borrador"])


class ConfiguracionPipelineTest(unittest.TestCase):
    def test_places_falla_antes_de_geocodificar(self):
        from main import correr_pipeline

        with (
            patch(
                "main.validar_configuracion_places",
                side_effect=RuntimeError("Falta GOOGLE_PLACES_API_KEY"),
            ),
            patch("main.geocodificar") as geocodificar,
        ):
            with self.assertRaisesRegex(RuntimeError, "GOOGLE_PLACES_API_KEY"):
                correr_pipeline("San Martin 800, Rosario", "cafeteria", 500)

        geocodificar.assert_not_called()

    def test_cache_solo_se_reutiliza_para_la_misma_consulta(self):
        from main import cargar_cache, guardar_cache

        with tempfile.TemporaryDirectory() as directorio:
            cache_dir = str(Path(directorio) / "competencia")
            with patch("main.CACHE_DIR", cache_dir):
                guardar_cache(
                    [{"nombre": "Cafe Demo", "lat": -32.95, "lon": -60.64}],
                    -32.95,
                    -60.64,
                    "cafeteria",
                    500,
                )
                coincidente = cargar_cache(
                    -32.95, -60.64, "cafeteria", 500
                )
                otro_rubro = cargar_cache(
                    -32.95, -60.64, "farmacia", 500
                )

        self.assertEqual(len(coincidente), 1)
        self.assertIsNone(otro_rubro)


if __name__ == "__main__":
    unittest.main()
