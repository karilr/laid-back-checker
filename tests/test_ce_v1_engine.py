import unittest

import ce_v1_engine as engine


class CEV1EngineTests(unittest.TestCase):
    def evaluate(self, **overrides):
        values = dict(
            ambient_min_c=-5,
            comfort_c=-5,
            limit_c=-12,
            extreme_c=-25,
            sensitivity_index=2,
            ground="건조",
            shelter="일반",
            wind_m_s=2,
            gust_m_s=4,
            precipitation="없음",
            ventilation="보통",
        )
        values.update(overrides)
        return engine.evaluate_ce_v1(**values)

    def test_comfort_boundary_is_suitable(self):
        result = self.evaluate(ambient_min_c=-5)
        self.assertEqual(result.verdict, "적합")
        self.assertEqual(result.comfort_margin_c, 0)

    def test_five_degrees_above_comfort_is_very_comfortable_band(self):
        self.assertEqual(self.evaluate(ambient_min_c=0).verdict, "매우 편안")

    def test_below_comfort_but_at_limit_is_caution(self):
        self.assertEqual(self.evaluate(ambient_min_c=-12).verdict, "주의 필요")

    def test_below_limit_is_unsuitable(self):
        self.assertEqual(self.evaluate(ambient_min_c=-13).verdict, "부적합")

    def test_extreme_boundary_is_unsuitable_inclusively(self):
        self.assertEqual(self.evaluate(ambient_min_c=-25).verdict, "부적합")

    def test_missing_limit_below_comfort_is_unsuitable(self):
        self.assertEqual(self.evaluate(ambient_min_c=-6, limit_c=None).verdict, "부적합")

    def test_environment_is_reported_as_warnings_not_score_penalties(self):
        baseline = self.evaluate(sensitivity_index=0, ground="건조", shelter="일반", wind_m_s=1, gust_m_s=2)
        warned = self.evaluate(
            sensitivity_index=4, ground="결빙", shelter="바람 노출",
            wind_m_s=9, gust_m_s=16, precipitation="눈", ventilation="환기 불량",
        )
        self.assertEqual(baseline.verdict, warned.verdict)
        self.assertGreaterEqual(len(warned.warnings), 5)

    def test_invalid_temperature_order_rejected(self):
        with self.assertRaises(ValueError):
            self.evaluate(comfort_c=-15, limit_c=-10)

    def test_negative_wind_rejected(self):
        with self.assertRaises(ValueError):
            self.evaluate(wind_m_s=-1)


if __name__ == "__main__":
    unittest.main()
