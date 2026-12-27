import math
import unittest

from demo_server import parse_forecast_query, parse_simulation_query, run_simulation
from forecast import forecast_preview


class DemoServerTests(unittest.TestCase):
    def test_simulation_uses_all_existing_strategies(self):
        result = run_simulation(24, 7, 0.6)
        self.assertEqual(result["source"], "hydraai.py")
        self.assertTrue(result["synthetic"])
        self.assertEqual(len(result["strategies"]), 4)
        self.assertEqual(result["strategies"][0]["onsite_saved_pct"], 0)

    def test_simulation_rejects_unsupported_controls(self):
        with self.assertRaises(ValueError):
            parse_simulation_query({"hours": ["25"]})
        with self.assertRaises(ValueError):
            parse_simulation_query({"energy_cap": ["nan"]})
        with self.assertRaises(ValueError):
            parse_forecast_query({"hour": ["8753"], "steps": ["24"]})

    def test_forecast_api_parameters_and_predictions(self):
        seed, hour, steps, site, energy_cap = parse_forecast_query(
            {
                "seed": ["7"],
                "hour": ["4700"],
                "steps": ["4"],
                "site": ["cool"],
                "energy_cap": ["0.3"],
            }
        )
        self.assertEqual((seed, hour, steps, site, energy_cap), (7, 4700, 4, "cool", 0.3))
        preview = forecast_preview(seed, hour, steps, energy_cap)
        forecast = preview["sites"][site]
        predictions = forecast["predictions_c"]
        self.assertEqual(len(predictions), steps)
        self.assertTrue(all(math.isfinite(value) for value in predictions))
        self.assertIn(forecast["cooling_mode"], ("wet", "hybrid", "dry"))


if __name__ == "__main__":
    unittest.main()
