import copy
import hashlib
import json
import unittest

import swp_v2_personal_calibration as calibration


def sample_record(i, model="swp_v2", target=None):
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
        "precipitation": "없음",
        "ground": "건조",
        "shelter": "일반",
        "ventilation": "보통",
        "verdict": "적합",
    }
    if target is not None:
        record["observed_cold_experience_v2"] = target
        record["rating_scale_version"] = "swp_v2_1_to_8"
    return record


class SWPV2FeatureTests(unittest.TestCase):
    def test_builds_seven_features_from_raw_inputs(self):
        features, note = calibration.build_swp_v2_features(sample_record(3))
        self.assertIsNotNone(features, note)
        self.assertEqual(len(features), 7)
        self.assertAlmostEqual(features["comfort_margin_c"], 3.0)
        self.assertIn("average_temperature_margin_c", features)
        self.assertIn("humidity_pct", features)

    def test_missing_average_temperature_or_humidity_excludes_record(self):
        for missing in ("avg_temp_c", "humidity_pct"):
            record = sample_record(1)
            record.pop(missing)
            features, note = calibration.build_swp_v2_features(record)
            self.assertIsNone(features)
            self.assertIn("개인 보정 입력 부족", note)

    def test_invalid_feature_values_rejected(self):
        features, _ = calibration.build_swp_v2_features(sample_record(2))
        bad = dict(features)
        bad["humidity_pct"] = 101
        with self.assertRaises(ValueError):
            calibration._validated_feature_vector(bad)


class SWPV2OrdinalRidgeTests(unittest.TestCase):
    def test_requires_thirty_records(self):
        records = [sample_record(i, target=i % 8 + 1) for i in range(29)]
        model, note = calibration.fit_swp_v2_ordinal_ridge(records)
        self.assertIsNone(model)
        self.assertIn("29개", note)

    def test_trains_only_on_swp_v2_eight_point_observations(self):
        records = [sample_record(i, target=i % 8 + 1) for i in range(40)]
        records += [sample_record(i, model="legacy", target=i % 5) for i in range(40)]
        records += [sample_record(i, model="swp_v1", target=i % 5) for i in range(40)]
        model, note = calibration.fit_swp_v2_ordinal_ridge(records)
        self.assertIsNotNone(model, note)
        self.assertEqual(model.sample_count, 40)
        features, _ = calibration.build_swp_v2_features(records[0])
        self.assertIn(model.predict_level(features), range(1, 9))

    def test_does_not_extrapolate_outside_training_range(self):
        records = [sample_record(i, target=i % 8 + 1) for i in range(40)]
        model, note = calibration.fit_swp_v2_ordinal_ridge(records)
        self.assertIsNotNone(model, note)
        features, _ = calibration.build_swp_v2_features(records[0])
        features["comfort_margin_c"] = 1000
        with self.assertRaises(ValueError):
            model.predict_level(features)

    def test_requires_rating_diversity_and_feature_diversity(self):
        records = [sample_record(i, target=3) for i in range(40)]
        model, note = calibration.fit_swp_v2_ordinal_ridge(records)
        self.assertIsNone(model)
        self.assertIn("3종류", note)

    def test_old_zero_to_four_scores_do_not_train(self):
        records = [sample_record(i, model="swp_v1", target=i % 5) for i in range(40)]
        model, _ = calibration.fit_swp_v2_ordinal_ridge(records)
        self.assertIsNone(model)


class SWPV2MigrationTests(unittest.TestCase):
    def test_ce_source_is_preserved_and_reassessment_copy_is_added(self):
        source = sample_record(1, model="legacy")
        source["observed_cold_rating"] = 3
        source["features"] = [100, 100, 100, 100]
        original = copy.deepcopy(source)
        migrated, summary = calibration.migrate_prior_records_to_swp_v2([source])
        self.assertEqual(len(migrated), 2)
        self.assertEqual(migrated[0], original)
        new = migrated[1]
        self.assertEqual(new["prediction_model"], "swp_v2")
        self.assertEqual(new["migrated_from_model"], "ce_v1")
        self.assertNotIn("features", new)
        self.assertIn("legacy_features_snapshot", new)
        self.assertEqual(new["source_observed_cold_rating_legacy_0_4"], 3)
        self.assertNotIn("observed_cold_experience_v2", new)
        self.assertFalse(new["swp_v2_calibration_eligible"])
        self.assertTrue(new["swp_v2_rating_migration_required"])
        self.assertEqual(summary["created"], 1)

    def test_swp_v1_source_is_reassessed_without_auto_remapping_old_score(self):
        source = sample_record(2, model="swp_v1")
        source["observed_cold_rating"] = 4
        migrated, summary = calibration.migrate_prior_records_to_swp_v2([source])
        converted = migrated[1]
        self.assertEqual(converted["migrated_from_model"], "swp_v1")
        self.assertEqual(converted["source_observed_cold_rating_legacy_0_4"], 4)
        self.assertIsNone(converted.get("observed_cold_experience_v2"))
        self.assertTrue(converted["swp_v2_rating_migration_required"])

    def test_missing_data_copy_is_retained_but_not_reassessed_or_trained(self):
        source = {"prediction_model": "legacy", "observed_cold_rating": 2, "verdict": "적합"}
        migrated, summary = calibration.migrate_prior_records_to_swp_v2([source])
        new = migrated[1]
        self.assertEqual(new["swp_v2_reassessment"]["status"], "not_reevaluated")
        self.assertFalse(new["swp_v2_calibration_eligible"])
        self.assertEqual(summary["reassessed"], 0)

    def test_migration_is_idempotent(self):
        source = sample_record(3, model="legacy")
        first, summary1 = calibration.migrate_prior_records_to_swp_v2([source])
        second, summary2 = calibration.migrate_prior_records_to_swp_v2(first)
        self.assertEqual(len(first), len(second))
        self.assertEqual(summary1["created"], 1)
        self.assertEqual(summary2["created"], 0)

    def test_does_not_double_migrate_ce_when_old_swp_v1_copy_exists(self):
        source = sample_record(4, model="legacy")
        canonical = json.dumps(source, ensure_ascii=False, sort_keys=True, default=str, separators=(",", ":"))
        old_migration_id = hashlib.sha256(f"0:{canonical}".encode("utf-8")).hexdigest()[:20]
        old_copy = dict(source)
        old_copy["prediction_model"] = "swp_v1"
        old_copy["swp_migration_id"] = old_migration_id
        old_copy["migrated_from_model"] = "ce_v1"
        migrated, summary = calibration.migrate_prior_records_to_swp_v2([source, old_copy])
        v2_copies = [r for r in migrated if r.get("prediction_model") == "swp_v2"]
        self.assertEqual(len(v2_copies), 1)
        self.assertEqual(v2_copies[0]["migrated_from_model"], "swp_v1")
        self.assertEqual(summary["created"], 1)

    def test_manual_reclassification_can_activate_complete_migrated_record(self):
        source = sample_record(5, model="legacy")
        source["observed_cold_rating"] = 2
        migrated, _ = calibration.migrate_prior_records_to_swp_v2([source])
        converted = migrated[1]
        features, _ = calibration.build_swp_v2_features(converted)
        self.assertIsNotNone(features)
        converted[calibration.FEATURE_SCHEMA] = features
        converted["observed_cold_experience_v2"] = 4  # user actively re-rates from memory
        converted["swp_v2_rating_migration_required"] = False
        converted["swp_v2_calibration_eligible"] = True
        model_records = [converted] + [sample_record(i + 20, target=i % 8 + 1) for i in range(39)]
        model, note = calibration.fit_swp_v2_ordinal_ridge(model_records)
        self.assertIsNotNone(model, note)


class SWPV2ProgressTests(unittest.TestCase):
    def test_progress_counts_only_complete_v2_rated_records(self):
        records = [sample_record(i, target=i % 8 + 1) for i in range(18)]
        records += [sample_record(i + 30) for i in range(4)]
        progress = calibration.progress_summary(records)
        self.assertEqual(progress["eligible_count"], 18)
        self.assertEqual(progress["unique_rating_count"], 8)
        self.assertGreaterEqual(progress["active_feature_count"], 3)
        self.assertEqual(progress["stage"], "개인 보정 준비 중")

    def test_migration_duplicates_count_once(self):
        record = sample_record(1, target=3)
        record["swp_v2_migration_id"] = "same-id"
        records = [record, dict(record)]
        progress = calibration.progress_summary(records)
        self.assertEqual(progress["eligible_count"], 1)


if __name__ == "__main__":
    unittest.main()
