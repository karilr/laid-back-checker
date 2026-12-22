import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ModelArchitectureTests(unittest.TestCase):
    def test_only_default_swp25_and_selectable_ce1_assessment_engines_exist(self):
        self.assertTrue((ROOT / "swp_v25_engine.py").is_file())
        self.assertTrue((ROOT / "ce_v1_engine.py").is_file())
        for name in ("swp_v1_engine.py", "swp_v2_engine.py"):
            self.assertFalse((ROOT / name).exists(), name)

    def test_main_imports_both_supported_models_and_separate_calibrators(self):
        tree = ast.parse((ROOT / "main.py").read_text(encoding="utf-8"))
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
        self.assertIn("swp_v25_engine", imports)
        self.assertIn("swp_v25_personal_calibration", imports)
        self.assertIn("ce_v1_engine", imports)
        self.assertIn("ce_v1_personal_calibration", imports)
        self.assertNotIn("swp_v1_engine", imports)
        self.assertNotIn("swp_v2_engine", imports)
        self.assertNotIn("swp_v2_personal_calibration", imports)

    def test_swp25_engine_has_no_older_swp_engine_dependency(self):
        tree = ast.parse((ROOT / "swp_v25_engine.py").read_text(encoding="utf-8"))
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
        self.assertFalse(any(name in ("swp_v1_engine", "swp_v2_engine") for name in imports))

    def test_model_selector_defaults_to_swp25_and_can_select_ce_v1(self):
        source = (ROOT / "main.py").read_text(encoding="utf-8")
        self.assertIn('self.current_model = swp_v25_engine.MODEL_ID', source)
        self.assertIn('self.legacy_model_btn.clicked.connect(lambda: self.set_model_mode("ce_v1"))', source)
        self.assertIn('if self.current_model == ce_v1_engine.MODEL_ID:', source)
        self.assertIn('self.analyze_ce_v1_conditions()', source)


if __name__ == "__main__":
    unittest.main()
