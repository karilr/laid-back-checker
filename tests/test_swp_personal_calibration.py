import unittest

from swp_personal_calibration import (
    FEATURE_SCHEMA,
    build_swp_features,
    fit_swp_ridge,
    migrate_ce_records_to_swp,
)


def sample_record(i, model="swp_v1", target=None):
    return {
        "saved_at": f"2026-12-{(i % 20) + 1:02d}T20:{i % 60:02d}",
        "prediction_model": model,
        "min_temp_c": -4.0 - (i % 8),
        "bag_comfort_c": -8.0 - (i % 3),
        "bag_limit_c": -15.0,
        "bag_extreme_c": -30.0,
        "mat_r_value": 3.2 + (i % 6) * 0.6,
        "wind_m_s": 1.0 + (i % 5),
        "gust_m_s": 3.0 + (i % 7),
        "sensitivity": ["안 탐", "조금 탐", "보통", "많이 탐", "엄청 탐"][i % 5],
        "observed_cold_rating": target if target is not None else float(i % 5),
        "verdict": "적합",
        "features": [999, 999, 999, 999],  # CE feature payload must never be used by SWP.
    }


class SWPFeatureTests(unittest.TestCase):
    def test_builds_swp_features_from_raw_fields(self):
        features, note = build_swp_features({
            "min_temp_c": -12,
            "bag_comfort_c": -8,
            "mat_r_value": 5.5,
            "wind_m_s": 4,
            "gust_m_s": 7,
            "sensitivity": "많이 탐",
        })
        self.assertIsNotNone(features)
        self.assertEqual(features["comfort_margin_c"], -4.0)
        self.assertEqual(features["pad_r_value_us"], 5.5)
        self.assertEqual(features["max_wind_gust_m_s"], 7.0)
        self.assertEqual(features["cold_sensitivity_index"], 3.0)

    def test_missing_required_field_is_not_fabricated(self):
        features, note = build_swp_features({
            "min_temp_c": -12,
            "bag_comfort_c": -8,
            "wind_m_s": 4,
            "sensitivity": "보통",
        })
        self.assertIsNone(features)
        self.assertIn("매트 R-value", note)


class SWPRidgeTests(unittest.TestCase):
    def test_uses_only_swp_records_and_returns_bounded_estimate(self):
        records = [sample_record(i, "swp_v1") for i in range(20)]
        records += [sample_record(i, "legacy", target=0) for i in range(20)]
        model, note = fit_swp_ridge(records)
        self.assertIsNotNone(model)
        self.assertEqual(model.sample_count, 20)
        features, _ = build_swp_features(records[0])
        prediction = model.predict(features)
        self.assertGreaterEqual(prediction, 0.0)
        self.assertLessEqual(prediction, 4.0)

    def test_does_not_extrapolate_beyond_training_feature_range(self):
        records = [sample_record(i, "swp_v1") for i in range(20)]
        model, _ = fit_swp_ridge(records)
        self.assertIsNotNone(model)
        features, _ = build_swp_features(records[0])
        features["comfort_margin_c"] = 100.0
        with self.assertRaises(ValueError):
            model.predict(features)

    def test_constant_observed_rating_does_not_create_personal_fit(self):
        records = [sample_record(i, "swp_v1", target=2) for i in range(20)]
        model, note = fit_swp_ridge(records)
        self.assertIsNone(model)
        self.assertIn("체감 추위 점수의 변화", note)

    def test_requires_minimum_training_records(self):
        model, note = fit_swp_ridge([sample_record(i) for i in range(19)])
        self.assertIsNone(model)
        self.assertIn("20개", note)

    def test_ignores_migration_rows_that_could_not_be_reassessed(self):
        records = [sample_record(i) for i in range(20)]
        records.append({
            **sample_record(99),
            "swp_reassessment": {"status": "not_reevaluated"},
            "swp_calibration_eligible": False,
        })
        model, note = fit_swp_ridge(records)
        self.assertIsNotNone(model)
        self.assertEqual(model.sample_count, 20)


class CEToSWPMigrationTests(unittest.TestCase):
    def test_migration_preserves_ce_source_and_appends_swp_copy(self):
        source = sample_record(2, "legacy", target=3)
        original = dict(source)
        migrated, summary = migrate_ce_records_to_swp([source])
        self.assertEqual(len(migrated), 2)
        self.assertEqual(migrated[0], original)
        swp_copy = migrated[1]
        self.assertEqual(swp_copy["prediction_model"], "swp_v1")
        self.assertEqual(swp_copy["legacy_features_snapshot"], original.get("features"))
        self.assertNotIn("features", swp_copy)
        self.assertEqual(swp_copy["migrated_from_model"], "ce_v1")
        self.assertIn(FEATURE_SCHEMA, swp_copy)
        self.assertTrue(swp_copy["swp_calibration_eligible"])
        self.assertEqual(swp_copy["source_verdict"], "적합")
        self.assertEqual(summary["created"], 1)
        self.assertEqual(summary["eligible"], 1)

    def test_migration_is_idempotent(self):
        first, summary = migrate_ce_records_to_swp([sample_record(1, "legacy", target=2)])
        second, summary2 = migrate_ce_records_to_swp(first)
        self.assertEqual(len(first), len(second))
        self.assertEqual(summary["created"], 1)
        self.assertEqual(summary2["created"], 0)

    def test_missing_inputs_are_migrated_but_not_used_for_ridge(self):
        source = {
            "prediction_model": "legacy",
            "min_temp_c": -10,
            "verdict": "적합",
            "observed_cold_rating": 2,
        }
        migrated, summary = migrate_ce_records_to_swp([source])
        copy = migrated[1]
        self.assertEqual(copy["prediction_model"], "swp_v1")
        self.assertEqual(copy["swp_reassessment"]["status"], "not_reevaluated")
        self.assertFalse(copy["swp_calibration_eligible"])
        self.assertEqual(summary["eligible"], 0)


if __name__ == "__main__":
    unittest.main()
