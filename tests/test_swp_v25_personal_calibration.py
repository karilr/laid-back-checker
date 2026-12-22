import unittest

import swp_v25_personal_calibration as calibration


def sample_record(i, model="swp_v25", target=None, old_schema=False):
    record = {
        "saved_at": f"2026-12-{(i % 20) + 1:02d}T20:{i % 60:02d}",
        "prediction_model": model,
        "min_temp_c": -5.0 - (i % 12),
        "avg_temp_c": -1.0 - (i % 9),
        "bag_comfort_c": -8.0 - (i % 4),
        "bag_limit_c": -16.0,
        "bag_extreme_c": -35.0,
        "bag_spec": "Comfort -8 Limit -16 Extreme -35",
        "mat_r_value": 3.8 + (i % 7) * 0.45,
        "mat_spec": "US R-value",
        "wind_m_s": 0.5 + (i % 6) * 0.8,
        "gust_m_s": 2.0 + (i % 8) * 0.9,
        "humidity_pct": 40.0 + (i % 6) * 8.0,
        "sensitivity": i % 5,
        "height_cm": 168,
        "weight_kg": 70,
        "observed_cold_experience_v25": target if target is not None else (i % 8) + 1,
        "rating_scale_version": "swp_v25_1_to_8",
        "swp_v25_calibration_eligible": True,
    }
    features, note = calibration.build_swp_v25_features(record)
    if features:
        record["swp_features_v2" if old_schema else calibration.FEATURE_SCHEMA] = features
    return record


class SWPV25FeatureTests(unittest.TestCase):
    def test_builds_seven_features_from_raw_inputs(self):
        features, note = calibration.build_swp_v25_features({
            "min_temp_c": -12,
            "avg_temp_c": -7,
            "bag_comfort_c": -8,
            "mat_r_value": 5.5,
            "wind_m_s": 4,
            "gust_m_s": 8,
            "humidity_pct": 70,
            "sensitivity": "많이 탐",
        })
        self.assertIsNotNone(features, note)
        self.assertEqual(len(features), 7)
        self.assertEqual(features["comfort_margin_c"], -4)
        self.assertEqual(features["cold_sensitivity_index"], 3)

    def test_missing_average_temperature_or_humidity_excludes_record(self):
        record = {
            "min_temp_c": -12, "bag_comfort_c": -8, "mat_r_value": 5,
            "wind_m_s": 3, "gust_m_s": 6, "sensitivity": 2,
        }
        features, note = calibration.build_swp_v25_features(record)
        self.assertIsNone(features)
        self.assertIn("야간 평균기온", note)
        record["avg_temp_c"] = -7
        features, note = calibration.build_swp_v25_features(record)
        self.assertIsNone(features)
        self.assertIn("습도", note)

    def test_invalid_feature_values_are_rejected(self):
        with self.assertRaises(ValueError):
            calibration._validated_feature_vector({name: 1 for name in calibration.FEATURE_NAMES} | {"humidity_pct": 101})


class SWPV25OrdinalCalibrationTests(unittest.TestCase):
    def test_requires_thirty_records(self):
        model, note = calibration.fit_swp_v25_ordinal_ridge([sample_record(i) for i in range(29)])
        self.assertIsNone(model)
        self.assertIn("29개", note)

    def test_trains_only_on_swp_v25_records(self):
        rows = [sample_record(i) for i in range(30)]
        model, note = calibration.fit_swp_v25_ordinal_ridge(rows)
        self.assertIsNotNone(model, note)
        self.assertEqual(model.sample_count, 30)
        self.assertGreaterEqual(model.predict_level(calibration._record_features(rows[0])), 1)
        old_rows = [sample_record(i, model="swp_v2") for i in range(40)]
        old_model, old_note = calibration.fit_swp_v25_ordinal_ridge(old_rows)
        self.assertIsNone(old_model)

    def test_reads_early_v25_feature_key_without_training_on_v2_records(self):
        rows = [sample_record(i, old_schema=True) for i in range(30)]
        model, note = calibration.fit_swp_v25_ordinal_ridge(rows)
        self.assertIsNotNone(model, note)
        self.assertEqual(model.sample_count, 30)
        legacy_v2 = [sample_record(i, model="swp_v2", old_schema=True) for i in range(30)]
        self.assertIsNone(calibration.fit_swp_v25_ordinal_ridge(legacy_v2)[0])

    def test_does_not_extrapolate_outside_training_range(self):
        rows = [sample_record(i) for i in range(30)]
        model, note = calibration.fit_swp_v25_ordinal_ridge(rows)
        self.assertIsNotNone(model, note)
        values = dict(rows[0][calibration.FEATURE_SCHEMA])
        values["pad_r_value_us"] = 100
        with self.assertRaises(ValueError):
            model.predict_level(values)

    def test_progress_counts_only_complete_v25_rated_records(self):
        rows = [sample_record(i) for i in range(12)] + [sample_record(i, model="swp_v2") for i in range(12)]
        result = calibration.progress_summary(rows)
        self.assertEqual(result["eligible_count"], 12)
        self.assertEqual(result["total_v25_records"], 12)


if __name__ == "__main__":
    unittest.main()
