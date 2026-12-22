import unittest

from tent_metadata import parse_rated_capacity, is_over_rated_capacity


class TentMetadataTests(unittest.TestCase):
    def test_exact_korean_labels_parse(self):
        self.assertEqual(parse_rated_capacity("1인용"), 1)
        self.assertEqual(parse_rated_capacity("2인용"), 2)
        self.assertEqual(parse_rated_capacity("3인용"), 3)

    def test_numeric_legacy_values_parse(self):
        self.assertEqual(parse_rated_capacity(2), 2)
        self.assertEqual(parse_rated_capacity(3.0), 3)

    def test_unknown_and_open_ended_values_do_not_become_exact_limits(self):
        for value in (None, "", "미확인", "4인용 이상", "인원 미상", True, 0, 2.5):
            with self.subTest(value=value):
                self.assertIsNone(parse_rated_capacity(value))

    def test_actual_occupancy_only_flags_over_capacity(self):
        self.assertFalse(is_over_rated_capacity(2, "2인용"))
        self.assertFalse(is_over_rated_capacity(1, "2인용"))
        self.assertTrue(is_over_rated_capacity(3, "2인용"))
        self.assertFalse(is_over_rated_capacity(5, "4인용 이상"))


if __name__ == "__main__":
    unittest.main()
