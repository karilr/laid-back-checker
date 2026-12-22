import json
import tempfile
import unittest
from pathlib import Path

import swp_weather_bridge as bridge


class WeatherBridgeTests(unittest.TestCase):
    def test_builds_profile_from_selected_model_cache(self):
        results = {"ECMWF IFS": {"hourly": {
            "temperature_2m": [-5, -6], "wind_speed_10m": [2, 3],
            "wind_gusts_10m": [4, 5], "relative_humidity_2m": [60, 65],
            "precipitation": [0, 0], "precipitation_probability": [0, 5], "snowfall": [0, 0],
        }}}
        indexes = {"ECMWF IFS": {"2026-12-22T18:00": 0, "2026-12-22T19:00": 1}}
        profile = bridge.build_hourly_profile(results, indexes, list(indexes["ECMWF IFS"]), "ECMWF IFS")
        self.assertEqual(len(profile), 2)
        self.assertEqual(profile[0]["temperature_c"], -5)
        self.assertEqual(profile[1]["wind_m_s"], 3)

    def test_save_and_load_preserves_other_user_data(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "my_save.json"
            path.write_text(json.dumps({"gear": [{"name": "tent"}], "settings": {"theme": "dark"}}), encoding="utf-8")
            profile = [
                {"time": "2026-12-22T18:00", "temperature_c": -5},
                {"time": "2026-12-22T19:00", "temperature_c": -6},
            ]
            bridge.save_hourly_profile(path, profile, location="용인", date="2026-12-22", model="ECMWF IFS")
            loaded = bridge.load_hourly_profile(path)
            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(saved["gear"][0]["name"], "tent")
            self.assertEqual(saved["settings"]["theme"], "dark")
            self.assertEqual(loaded["profile"], profile)
            self.assertEqual(loaded["model_label"], "ECMWF")

    def test_corrupt_save_file_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "my_save.json"
            original = "{broken json"
            path.write_text(original, encoding="utf-8")
            profile = [
                {"time": "2026-12-22T18:00", "temperature_c": -5},
                {"time": "2026-12-22T19:00", "temperature_c": -6},
            ]
            with self.assertRaises(ValueError):
                bridge.save_hourly_profile(path, profile, location="용인", date="2026-12-22", model="ECMWF IFS")
            self.assertEqual(path.read_text(encoding="utf-8"), original)


if __name__ == "__main__":
    unittest.main()
