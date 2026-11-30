"""No-preference votes cannot become wins, half-wins or fitted thresholds."""

import unittest

from score_teacher_pairs import parse_answers, score_feedback


class TeacherPairsTest(unittest.TestCase):
    def test_ties_are_excluded(self):
        rows = []
        for number in range(1, 9):
            rows.append(
                {
                    "pair": number,
                    "category": "close_call",
                    "A": {
                        f"{k}_gameplay": 80 for k in ("shape", "gap", "colour", "total")
                    },
                    "B": {
                        f"{k}_gameplay": 20 for k in ("shape", "gap", "colour", "total")
                    },
                }
            )
        result = score_feedback(rows, parse_answers("1A 2A 3B 4= 5A 6= 7A 8A"))
        self.assertEqual(result["decisive_pairs"], 6)
        self.assertEqual(result["no_preference_pairs"], 2)
        self.assertEqual(
            result["agreements"], dict.fromkeys(("shape", "gap", "colour", "total"), 5)
        )
        self.assertFalse(result["weights_fitted"])

    def test_duplicate_or_missing_votes_are_not_silently_counted(self):
        for text in ("1A 2B", "1A 2B 3A 4= 5A 6= 7B 7A", "1A 2B 3A 4= 5A 6= 7B 8?"):
            with self.assertRaises(ValueError):
                parse_answers(text)
