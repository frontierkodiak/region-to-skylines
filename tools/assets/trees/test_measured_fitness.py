"""Known-hole fixtures and behaviour of independent/reweightable sub-scores."""

import unittest

import numpy as np

from measured_fitness import extract_traits, score_traits


class MeasuredFitnessTest(unittest.TestCase):
    def fixture(self, domain):
        bg = [170, 210, 245] if domain == "photo" else [110, 110, 70]
        image = np.full((40, 40, 3), bg, dtype=np.uint8)
        mask = np.zeros((40, 40), dtype=bool)
        mask[10:30, 10:30] = True
        image[mask] = [30, 130, 40]
        image[18:22, 18:22] = bg
        return extract_traits(image, mask, domain=domain)[0]

    def test_known_sky_and_ground_holes(self):
        for domain in ("photo", "native"):
            features = self.fixture(domain)
            self.assertAlmostEqual(features["gap_fraction"], 0.04)
            self.assertEqual(features["height_width_ratio"], 1)

    def test_independent_subscores_and_reweighting(self):
        vectors = self.fixture("photo")["vectors"]
        targets = {k: [v, v] for k, v in vectors.items()}
        perfect = score_traits(vectors, targets)
        self.assertEqual(perfect["total"], 100)
        changed = {**vectors, "gap": [0.8]}
        score = score_traits(changed, targets)
        self.assertEqual(score["subscores"]["shape"], 100)
        self.assertEqual(score["subscores"]["colour"], 100)
        self.assertLess(score["subscores"]["gap"], 1)
        self.assertEqual(
            score_traits(changed, targets, {"shape": 1, "gap": 0, "colour": 0})[
                "total"
            ],
            100,
        )

    def test_shaded_green_is_not_sky(self):
        image = np.full((40, 40, 3), [170, 210, 245], dtype=np.uint8)
        mask = np.zeros((40, 40), dtype=bool)
        mask[10:30, 10:30] = True
        image[mask] = [50, 80, 90]
        image[12:17, 12:17] = [30, 130, 40]
        traits, _ = extract_traits(image, mask, domain="photo")
        self.assertLess(traits["gap_fraction"], 0.01)

    def test_missing_distribution_is_not_a_perfect_score(self):
        vectors = self.fixture("photo")["vectors"]
        with self.assertRaises(ValueError):
            score_traits(vectors, {k: [v] for k, v in vectors.items()})
