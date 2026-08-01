import unittest
from unittest.mock import MagicMock, patch

import requests

from geocode import normalizar_direccion_rosario
from overpass_client import buscar_competencia


class GeocodificacionTest(unittest.TestCase):
    def test_normaliza_altura_y_agrega_rosario(self):
        self.assertEqual(
            normalizar_direccion_rosario("San Martin al 800"),
            "San Martin 800, Rosario",
        )

    def test_conserva_direccion_que_ya_incluye_rosario(self):
        self.assertEqual(
            normalizar_direccion_rosario("Cordoba 1500, Rosario"),
            "Cordoba 1500, Rosario",
        )


class OverpassTest(unittest.TestCase):
    def _respuesta_exitosa(self):
        respuesta = MagicMock()
        respuesta.raise_for_status.return_value = None
        respuesta.json.return_value = {
            "elements": [
                {
                    "type": "node",
                    "lat": -32.95,
                    "lon": -60.64,
                    "tags": {"name": "Cafe Demo"},
                }
            ]
        }
        return respuesta

    def test_consulta_overpass_por_get(self):
        with patch(
            "overpass_client.requests.get",
            return_value=self._respuesta_exitosa(),
        ) as get:
            negocios = buscar_competencia(
                -32.95, -60.64, "cafeteria", 500
            )

        self.assertEqual(len(negocios), 1)
        get.assert_called_once()
        self.assertIn("data", get.call_args.kwargs["params"])

    def test_reintenta_un_timeout(self):
        with (
            patch(
                "overpass_client.requests.get",
                side_effect=[requests.Timeout("timeout"), self._respuesta_exitosa()],
            ) as get,
            patch("overpass_client.time.sleep"),
        ):
            negocios = buscar_competencia(
                -32.95, -60.64, "cafeteria", 500
            )

        self.assertEqual(len(negocios), 1)
        self.assertEqual(get.call_count, 2)


if __name__ == "__main__":
    unittest.main()
