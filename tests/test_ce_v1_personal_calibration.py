import unittest

import ce_v1_personal_calibration as calibration


def row(i, model="ce_v1", target=None):
    features = [i * 0.1, i * 0.03, i * 0.02, float(i % 5)]
    return {
        "prediction_model": model,
        "features": features,
        "observed_cold_rating": float((i % 5) if target is None else target),
    }


class CEV1PersonalCalibrationTests(unittest.TestCase):
    def test_uses_only_ce_and_old_legacy_records(self):
        records = [row(i) for i in range(8)]
        records += [row(i, model="legacy") for i in range(8)]
        records += [row(i, model="swp_v25") for i in range(20)]
        eligible = calibration.eligible_records(records)
        self.assertEqual(len(eligible), 16)

    def test_missing_model_key_is_treated_as_old_legacy_record(self):
        record = {"features": [0.1, 0.2, 0.3, 2.0], "observed_cold_rating": 2}
        self.assertEqual(len(calibration.eligible_records([record])), 1)

    def test_training_waits_for_minimum_ce_records(self):
        model, note = calibration.fit_ridge([row(i) for i in range(7)])
        self.assertIsNone(model)
        self.assertIn("최소 8개", note)

    def test_model_fits_sufficient_varied_ce_records(self):
        model, note = calibration.fit_ridge([row(i) for i in range(12)])
        self.assertIsNotNone(model)
        self.assertIn("Ridge", note)
        estimate = calibration.predict(model, [0.3, 0.09, 0.06, 3.0])
        self.assertGreaterEqual(estimate, 0)
        self.assertLessEqual(estimate, 4)

    def test_swp25_only_records_do_not_train_ce(self):
        model, _ = calibration.fit_ridge([row(i, model="swp_v25") for i in range(40)])
        self.assertIsNone(model)


    def test_eligibility_check_does_not_mutate_source_records(self):
        record = row(3)
        snapshot = {key: (value[:] if isinstance(value, list) else value) for key, value in record.items()}
        calibration.eligible_records([record])
        self.assertEqual(record, snapshot)

    def test_feature_builder_returns_four_original_features(self):
        features = calibration.build_features(
            comfort_c=-10, minimum_c=-15, pad_r_value=3.0,
            height_cm=170, weight_kg=70, sensitivity_index=2,
        )
        self.assertEqual(len(features), 4)
        self.assertAlmostEqual(features[0], 0.5)
        self.assertAlmostEqual(features[1], 0.25)


if __name__ == "__main__":
    unittest.main()
