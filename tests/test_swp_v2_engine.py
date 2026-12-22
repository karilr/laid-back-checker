import unittest

import swp_v2_engine as engine


class SWPV2AssessmentTests(unittest.TestCase):
    def evaluate(self, **kwargs):
        values = {
            "ambient_min_c": -5,
            "comfort_c": -10,
            "limit_c": -17,
            "extreme_c": -35,
            "pad_r_value": 5.5,
            "wind_m_s": 2.0,
            "gust_m_s": 4.0,
            "humidity_pct": 60.0,
        }
        values.update(kwargs)
        return engine.evaluate_swp_v2(**values)

    def test_five_level_comfort_range_with_high_pad(self):
        result = self.evaluate()
        self.assertEqual(result.overall_level, 1)
        self.assertEqual(result.verdict, "여유 있음")

    def test_exact_comfort_is_level_two(self):
        result = self.evaluate(ambient_min_c=-10)
        self.assertEqual(result.overall_level, 2)
        self.assertEqual(result.bag_status, "Comfort 경계")

    def test_below_comfort_above_limit_is_caution(self):
        result = self.evaluate(ambient_min_c=-12)
        self.assertEqual(result.overall_level, 3)

    def test_exact_limit_is_risk(self):
        result = self.evaluate(ambient_min_c=-17)
        self.assertEqual(result.overall_level, 4)

    def test_exact_extreme_is_unsuitable(self):
        result = self.evaluate(ambient_min_c=-35)
        self.assertEqual(result.overall_level, 5)

    def test_r_below_four_limits_overall_level(self):
        result = self.evaluate(pad_r_value=3.99)
        self.assertGreaterEqual(result.overall_level, 3)
        self.assertTrue(result.pad_limited)

    def test_missing_pad_is_not_assumed_to_be_zero_but_limits_assessment(self):
        result = self.evaluate(pad_r_value=None)
        self.assertGreaterEqual(result.overall_level, 3)
        self.assertEqual(result.pad_status, "미평가")
        self.assertIn("낮음", result.confidence)

    def test_rain_adds_warning_without_temperature_penalty(self):
        baseline = self.evaluate()
        rainy = self.evaluate(precipitation="비")
        self.assertIn("비 예보", " ".join(rainy.warnings))
        self.assertGreaterEqual(rainy.overall_level, baseline.overall_level)

    def test_user_height_warns_only_against_explicit_bag_spec(self):
        no_spec = self.evaluate(user_height_cm=190, bag_user_height_max_cm=None)
        with_spec = self.evaluate(user_height_cm=190, bag_user_height_max_cm=185)
        self.assertFalse(any("신장" in w for w in no_spec.warnings))
        self.assertTrue(any("신장" in w for w in with_spec.warnings))
        self.assertGreaterEqual(with_spec.overall_level, 3)

    def test_weight_is_context_only(self):
        a = self.evaluate(user_weight_kg=55)
        b = self.evaluate(user_weight_kg=120)
        self.assertEqual(a.overall_level, b.overall_level)

    def test_nan_and_infinity_rejected(self):
        for name, value in (("ambient_min_c", float("nan")), ("pad_r_value", float("inf")), ("wind_m_s", float("nan"))):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    self.evaluate(**{name: value})

    def test_invalid_temperature_order_rejected(self):
        with self.assertRaises(ValueError):
            self.evaluate(limit_c=-5)

    def test_invalid_humidity_rejected(self):
        with self.assertRaises(ValueError):
            self.evaluate(humidity_pct=101)


if __name__ == "__main__":
    unittest.main()
