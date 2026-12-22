import unittest

from swp_v1_engine import classify_pad_r_value, evaluate_swp_v1


class SWPV1PadBaselineTests(unittest.TestCase):
    def test_below_winter_baseline(self):
        status, below, _ = classify_pad_r_value(3.99)
        self.assertEqual(status, "기준선 미달")
        self.assertTrue(below)

    def test_winter_baseline_includes_r4(self):
        status, below, _ = classify_pad_r_value(4.0)
        self.assertEqual(status, "동계 기본선 충족")
        self.assertFalse(below)

    def test_winter_baseline_upper_edge(self):
        status, below, _ = classify_pad_r_value(5.49)
        self.assertEqual(status, "동계 기본선 충족")
        self.assertFalse(below)

    def test_extreme_cold_line_starts_at_r55(self):
        status, below, _ = classify_pad_r_value(5.5)
        self.assertEqual(status, "혹한기 권장선 충족")
        self.assertFalse(below)

    def test_below_r4_downgrades_once(self):
        result = evaluate_swp_v1(
            ambient_min_c=-5,
            comfort_c=-5,
            limit_c=-10,
            extreme_c=-20,
            pad_r_value=3.99,
        )
        self.assertEqual(result.base_verdict, "적합")
        self.assertEqual(result.verdict, "주의 필요")
        self.assertTrue(result.pad_downgraded)

    def test_r4_and_above_do_not_downgrade(self):
        for value in (4.0, 4.5, 5.49, 5.5, 6.2):
            with self.subTest(r_value=value):
                result = evaluate_swp_v1(
                    ambient_min_c=-5,
                    comfort_c=-5,
                    limit_c=-10,
                    extreme_c=-20,
                    pad_r_value=value,
                )
                self.assertEqual(result.verdict, "적합")
                self.assertFalse(result.pad_downgraded)


    def test_nan_r_value_is_rejected(self):
        with self.assertRaises(ValueError):
            classify_pad_r_value(float("nan"))

    def test_infinite_r_value_is_rejected(self):
        with self.assertRaises(ValueError):
            classify_pad_r_value(float("inf"))

    def test_invalid_bag_temperature_order_is_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_swp_v1(
                ambient_min_c=-10, comfort_c=-5, limit_c=-2, extreme_c=-20, pad_r_value=5.0
            )

    def test_non_finite_forecast_temperature_is_rejected(self):
        with self.assertRaises(ValueError):
            evaluate_swp_v1(
                ambient_min_c=float("nan"), comfort_c=-5, limit_c=-10, extreme_c=-20
            )

    def test_missing_r_value_is_not_downgraded(self):
        result = evaluate_swp_v1(
            ambient_min_c=-5,
            comfort_c=-5,
            limit_c=-10,
            extreme_c=-20,
            pad_r_value=None,
        )
        self.assertEqual(result.pad_status, "미평가")
        self.assertEqual(result.verdict, "적합")
        self.assertFalse(result.pad_downgraded)


if __name__ == "__main__":
    unittest.main()
