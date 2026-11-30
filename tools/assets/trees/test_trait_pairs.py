"""Informative selection respects the requested category counts and disagreement."""

import unittest

from trait_blind_pairs import choose_pairs


class TraitPairsTest(unittest.TestCase):
    def test_categories_and_real_disagreements(self):
        rows = []
        for genus in ("Gleditsia", "Tilia", "Ulmus"):
            for i in range(6):
                rows.append(
                    {
                        "id": f"ours{genus}15variant{i}",
                        "genus": genus,
                        "kind": "ours",
                        "total_gameplay": 30 + i * 0.3,
                        "colour_gameplay": 80 - i,
                    }
                )
        for genus, name in (
            ("Tilia", "2402946167.Bigleaf Linden_Data"),
            ("Ulmus", "2456536855.American Elm_Data"),
        ):
            rows.append(
                {
                    "id": name,
                    "genus": genus,
                    "kind": "workshop",
                    "total_gameplay": 60,
                    "colour_gameplay": 65,
                }
            )
        pairs = choose_pairs(rows)
        self.assertEqual([p["category"] for p in pairs].count("disagreement"), 4)
        self.assertEqual([p["category"] for p in pairs].count("workshop"), 2)
        self.assertEqual([p["category"] for p in pairs].count("close_call"), 2)
        self.assertEqual(
            len({frozenset((p["left"]["id"], p["right"]["id"])) for p in pairs}), 8
        )
        for pair in pairs:
            self.assertEqual(pair["left"]["genus"], pair["right"]["genus"])
            if pair["category"] == "disagreement":
                self.assertLess(pair["total_delta"] * pair["alternative_delta"], 0)

    def test_no_disagreement_is_not_fabricated(self):
        rows = [
            {
                "id": str(i),
                "kind": "ours",
                "genus": "Tilia",
                "total_gameplay": i,
                "colour_gameplay": i,
            }
            for i in range(6)
        ]
        with self.assertRaises(ValueError):
            choose_pairs(rows)
