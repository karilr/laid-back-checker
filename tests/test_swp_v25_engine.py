import unittest

import swp_v25_engine as engine


class SWPV25EngineTests(unittest.TestCase):
    def base(self, **overrides):
        values = dict(
            ambient_min_c=-8, ambient_avg_c=-4, comfort_c=-10,
            limit_c=-17, extreme_c=-35, pad_r_value=5.5,
            wind_m_s=2, gust_m_s=4, humidity_pct=60,
            user_height_cm=168, user_weight_kg=78,
            tent_name="테스트 텐트", tent_rated_capacity="2인용",
            tent_wall_type="더블월", actual_people=1,
        )
        values.update(overrides)
        return engine.evaluate_swp_v25(**values)

    def test_bsa_matches_gg_formula(self):
        value = engine.body_surface_area_m2(170, 70)
        self.assertAlmostEqual(value, 1.79, delta=0.08)

    def test_time_weighted_cold_exposure_integrates_below_comfort(self):
        profile = [
            {"time": "2026-12-22T18:00:00+09:00", "temperature_c": -8},
            {"time": "2026-12-22T19:00:00+09:00", "temperature_c": -12},
            {"time": "2026-12-22T20:00:00+09:00", "temperature_c": -8},
        ]
        summary = engine.summarize_night_profile(profile, -10)
        self.assertIsNotNone(summary)
        self.assertAlmostEqual(summary.hours_below_comfort, 1.0, places=5)
        self.assertAlmostEqual(summary.degree_hours_below_comfort_c_h, 1.0, places=5)

    def test_profile_can_override_manual_min_and_mean(self):
        profile = [
            {"time": "2026-12-22T18:00:00", "temperature_c": -6},
            {"time": "2026-12-22T19:00:00", "temperature_c": -8},
            {"time": "2026-12-22T20:00:00", "temperature_c": -10},
        ]
        result = self.base(night_profile=profile)
        self.assertAlmostEqual(result.comfort_margin_c, 0.0)
        self.assertAlmostEqual(result.profile.min_temperature_c, -10)

    def test_hourly_profile_overrides_inconsistent_manual_min_and_average(self):
        profile = [
            {"time": "2026-12-22T18:00:00", "temperature_c": -7},
            {"time": "2026-12-22T19:00:00", "temperature_c": -9},
        ]
        result = self.base(ambient_min_c=-3, ambient_avg_c=-5, night_profile=profile)
        self.assertEqual(result.profile.min_temperature_c, -9)
        self.assertAlmostEqual(result.comfort_margin_c, 1)

    def test_profile_gaps_are_not_extrapolated(self):
        profile = [
            {"time": "2026-12-22T18:00:00", "temperature_c": -6},
            {"time": "2026-12-22T22:00:00", "temperature_c": -10},
        ]
        summary = engine.summarize_night_profile(profile, -8)
        self.assertEqual(summary.covered_hours, 0)
        self.assertEqual(summary.hours_below_comfort, 0)

    def test_pad_and_temperature_gates_reuse_conservative_boundaries(self):
        result = self.base(ambient_min_c=-17)
        self.assertEqual(result.overall_level, 4)
        self.assertEqual(result.verdict, "위험")

    def test_body_dimensions_are_diagnostic_not_grade_penalty(self):
        a = self.base(user_height_cm=160, user_weight_kg=50)
        b = self.base(user_height_cm=190, user_weight_kg=120)
        self.assertEqual(a.overall_level, b.overall_level)
        self.assertIsNotNone(a.relative_bsa_per_kg)

    def test_wet_bag_adds_warning_without_fabricating_temperature_penalty(self):
        dry = self.base(bag_condition="건조")
        wet = self.base(bag_condition="젖음")
        self.assertEqual(dry.overall_level, wet.overall_level)
        self.assertTrue(any("젖음" in item for item in wet.warnings))

    def test_rated_capacity_warning_does_not_change_grade(self):
        normal = self.base(actual_people=2, tent_rated_capacity="2인용")
        crowded = self.base(actual_people=3, tent_rated_capacity="2인용")
        self.assertEqual(normal.overall_level, crowded.overall_level)
        self.assertTrue(any("표기 정원" in item for item in crowded.warnings))

    def test_measured_indoor_values_only_calculate_dew_point_no_condensation_prediction(self):
        result = self.base(indoor_temp_c=2, indoor_humidity_pct=80)
        expected = engine.magnus_dew_point_c(2, 80)
        self.assertAlmostEqual(result.indoor_dew_point_c, expected, places=7)
        self.assertFalse(hasattr(result, "condensation"))
        self.assertFalse(hasattr(engine, "evaluate_condensation_reference"))
        self.assertTrue(any("결로 발생 여부·위험도" in item for item in result.diagnostics))

    def test_no_indoor_measurements_produce_no_dew_point_or_risk_estimate(self):
        result = self.base()
        self.assertIsNone(result.indoor_dew_point_c)
        self.assertFalse(any("결로 참고 진단" in item for item in result.diagnostics))

    def test_invalid_indoor_humidity_rejected_by_dew_point_calculation(self):
        with self.assertRaises(ValueError):
            self.base(indoor_temp_c=2, indoor_humidity_pct=0)

    def test_invalid_profile_values_rejected(self):
        with self.assertRaises(ValueError):
            engine.summarize_night_profile([
                {"time": "2026-12-22T18:00:00", "temperature_c": -5, "humidity_pct": 150}
            ], -10)

    def test_invalid_min_average_rejected(self):
        with self.assertRaises(ValueError):
            self.base(ambient_min_c=-3, ambient_avg_c=-5)


if __name__ == "__main__":
    unittest.main()
