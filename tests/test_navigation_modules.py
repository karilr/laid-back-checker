import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MAIN = ROOT / "main.py"


class NavigationModuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = ast.parse(MAIN.read_text(encoding="utf-8"))
        cls.classes = {node.name for node in cls.tree.body if isinstance(node, ast.ClassDef)}
        cls.main_window = next(
            node for node in cls.tree.body
            if isinstance(node, ast.ClassDef) and node.name == "MainWindow"
        )

    def test_weather_crosscheck_class_is_present(self):
        self.assertIn("WeatherCrosscheck", self.classes)

    def test_restriction_map_classes_are_present(self):
        self.assertIn("RestrictionMap", self.classes)
        self.assertIn("KoreaMapCanvas", self.classes)

    def test_navigation_factories_resolve_weather_and_map(self):
        source = MAIN.read_text(encoding="utf-8")
        self.assertIn('1: lambda: WeatherCrosscheck(self.save_path)', source)
        self.assertIn('4: lambda: RestrictionMap()', source)
        self.assertIn('("nav_weather.png", "날씨 교차분석", 1)', source)
        self.assertIn('("nav_map.png", "야영 제한 지도", 4)', source)

    def test_weather_module_can_export_swp25_night_profile(self):
        source = MAIN.read_text(encoding="utf-8")
        bridge = (ROOT / "swp_weather_bridge.py").read_text(encoding="utf-8")
        self.assertIn("import swp_weather_bridge", source)
        self.assertIn("swp_weather_bridge.save_hourly_profile", source)
        self.assertIn("swp_weather_bridge.load_hourly_profile", source)
        self.assertIn('self.send_to_simulator_btn.clicked.connect(self.send_to_simulator)', source)
        self.assertIn('PROFILE_KEY = "swp25_night_profile"', bridge)


if __name__ == "__main__":
    unittest.main()
