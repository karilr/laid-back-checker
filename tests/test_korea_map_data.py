import base64
import json
import unittest
import zlib

import korea_map_data


class KoreaMapGeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = json.loads(zlib.decompress(base64.b64decode(korea_map_data.DATA_B64)))

    def test_bundled_dataset_has_expected_feature_count(self):
        self.assertEqual(len(self.payload["f"]), 252)

    def test_all_features_have_names_codes_and_polygons(self):
        for feature in self.payload["f"]:
            self.assertTrue(feature.get("n"))
            self.assertTrue(feature.get("c"))
            self.assertTrue(feature.get("p"))

    def test_normalized_coordinates_are_inside_100k_grid(self):
        for feature in self.payload["f"]:
            for polygon in feature["p"]:
                for ring in polygon:
                    self.assertGreaterEqual(len(ring), 3)
                    for point in ring:
                        self.assertEqual(len(point), 2)
                        self.assertTrue(0 <= point[0] <= 100000)
                        self.assertTrue(0 <= point[1] <= 100000)

    def test_projection_bounds_are_valid(self):
        min_x, min_y, max_x, max_y = self.payload["b"]
        self.assertLess(min_x, max_x)
        self.assertLess(min_y, max_y)


if __name__ == "__main__":
    unittest.main()
