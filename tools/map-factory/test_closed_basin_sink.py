import unittest

import numpy as np
from scipy import ndimage

from diagnostics.closed_basin_sink import Q, arrays


class ClosedBasinFixture(unittest.TestCase):
    def test_complete_six_disjoint_closed_bodies(self):
        terrain, water, labels, bodies, sources, points = arrays()
        self.assertEqual(len(bodies), 6)
        self.assertEqual(ndimage.label(water > 0)[1], 6)
        self.assertEqual(len(points), 150)
        self.assertEqual(len(sources), 4)
        for body in bodies:
            mask = labels == body["id"]
            self.assertEqual(int(mask.sum()), body["cells"])
            self.assertTrue(np.all(terrain[mask] + water[mask] == 100 * Q))
            self.assertTrue(np.all(water[mask] == 32 * Q))
            rim = ndimage.binary_dilation(mask, np.ones((3, 3))) & ~mask
            self.assertTrue(np.all(terrain[rim] == 110 * Q))
            self.assertFalse(
                mask[0].any() or mask[-1].any() or mask[:, 0].any() or mask[:, -1].any()
            )

    def test_rate_factor_is_predeclared_and_positions_are_owned(self):
        terrain, water, labels, bodies, sources, _ = arrays()
        self.assertEqual(
            [round(s["output_capacity"] * 65535) for s in sources],
            [128, 65535, 128, 65535],
        )
        self.assertEqual([round(s["capacity"] * 65535) for s in sources], [128] * 4)
        for body in bodies:
            if body["control_id"] is None:
                self.assertEqual(body["treatment"], "none")
                continue
            source = sources[body["control_id"] - 1]
            col, row = (int((source["position"][k] + 8640) / 16) for k in [0, 2])
            self.assertEqual(int(labels[row, col]), body["id"])
            self.assertEqual(
                source["target"] * Q, int(terrain[row, col]) + int(water[row, col])
            )


if __name__ == "__main__":
    unittest.main()
