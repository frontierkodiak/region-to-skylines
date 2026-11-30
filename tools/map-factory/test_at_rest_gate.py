import unittest

import numpy as np
from scipy import ndimage

from at_rest_gate import gate
from at_rest_water import drop_failed, keeper, merged_proposal, reach_proposal


class AtRestGateTests(unittest.TestCase):
    def test_impossible_upper_reach_does_not_erase_a_feasible_terminal(self):
        original = np.full((33, 225), 400 * 64, dtype=np.int32)
        original[10:22, :] = 100 * 64
        original[10:22, 80:160] = 130 * 64
        original[10:22, 160:] = 200 * 64
        original[9, 160:] = 20 * 64
        mask = np.zeros_like(original, dtype=bool)
        mask[10:22, 1:224] = True
        proposal, reason = reach_proposal(original, mask, np.zeros_like(mask), True)
        self.assertIsNone(reason)
        terrain, water, sources = proposal
        result = gate(
            terrain / 64, water / 64, sources, original_heightmap=original / 64
        )
        self.assertTrue(result["pass"], result)
        self.assertGreater(np.count_nonzero(water[:, :80]), 0)
        self.assertEqual(np.count_nonzero(water[:, 160:]), 0)
        self.assertTrue(sources[0]["split_reach_refusals"])

    def test_weir_receiver_outside_body_crop_is_checked_on_full_heightmap(self):
        terrain = np.full((49, 81), 44.0)
        water = np.zeros_like(terrain)
        upper = np.zeros_like(terrain, dtype=bool)
        upper[10:22, 50:70] = True
        lower = np.zeros_like(upper)
        lower[25:37, 10:30] = True
        terrain[upper], water[upper] = 8, 32
        terrain[lower], water[lower] = 4, 32
        terrain[20:22, 30:50] = 40
        terrain[20:25, 28:30] = 40
        result = gate(terrain, water, [keeper(lower, 36 * 64)])
        self.assertTrue(result["pass"], result)
        upper_body = next(b for b in result["bodies"] if b["surface_m"] == 40)
        self.assertEqual(upper_body["outlet"]["kind"], "weir")
        self.assertGreater(len(upper_body["outlet"]["crest_nodes"]), 20)

    def test_two_equal_stage_branches_share_one_lower_receiving_reach(self):
        terrain = np.full((49, 65), 44.0)
        water = np.zeros_like(terrain)
        lower = np.zeros_like(terrain, dtype=bool)
        lower[10:35, 1:25] = True
        first = np.zeros_like(lower)
        first[10:22, 27:49] = True
        second = np.zeros_like(lower)
        second[23:35, 27:49] = True
        terrain[lower], water[lower] = 4, 32
        terrain[first | second], water[first | second] = 8, 32
        terrain[10:35, 25:27] = 40
        result = gate(terrain, water, [keeper(lower, 36 * 64)])
        self.assertTrue(result["pass"], result)
        branches = [b for b in result["bodies"] if b["surface_m"] == 40]
        self.assertEqual(len(branches), 2)
        self.assertTrue(all(b["outlet"]["kind"] == "weir" for b in branches))

    def test_diagonal_major_river_keeps_a_connected_stepped_water_chain(self):
        axis = np.zeros((97, 97), dtype=bool)
        np.fill_diagonal(axis, True)
        corridor = ndimage.binary_dilation(axis, structure=np.ones((9, 9)))
        rows, cols = np.indices(axis.shape)
        original = np.full(axis.shape, 400 * 64, dtype=np.int32)
        original[corridor] = np.rint((100 + 0.5 * (rows + cols))[corridor] * 64).astype(
            np.int32
        )
        mask = corridor.copy()
        mask[[0, -1], :] = False
        mask[:, [0, -1]] = False
        proposal, reason = reach_proposal(original, mask, np.zeros_like(mask), True)
        self.assertIsNone(reason)
        terrain, water, sources = proposal
        result = gate(
            terrain / 64, water / 64, sources, original_heightmap=original / 64
        )
        self.assertTrue(result["pass"], result)
        self.assertGreater(np.count_nonzero(water[axis]), len(water) // 2)
        self.assertGreater(len(result["bodies"]), 1)

    def test_long_rising_valley_splits_into_cut_bounded_weir_reaches(self):
        original = np.full((49, 161), 300 * 64, dtype=np.int32)
        mask = np.zeros_like(original, dtype=bool)
        mask[20:30, 1:145] = True
        for col in range(161):
            original[20:30, col] = (100 + col) * 64
        proposal, reason = reach_proposal(original, mask, np.zeros_like(mask), True)
        self.assertIsNone(reason)
        terrain, water, sources = proposal
        result = gate(
            terrain / 64, water / 64, sources, original_heightmap=original / 64
        )
        self.assertTrue(result["pass"], result)
        self.assertGreater(len(result["bodies"]), 3)
        self.assertLessEqual(int((original - terrain).max()), 80 * 64)
        self.assertEqual(len(sources), 1)

    def test_sea_is_exempt_but_inland_banks_and_depth_still_apply(self):
        terrain = np.full((33, 65), 44.0)
        water = np.zeros_like(terrain)
        sea = np.zeros_like(terrain, dtype=bool)
        sea[:, :12] = True
        terrain[sea], water[sea] = 35, 1
        body = np.zeros_like(sea)
        body[10:22, 12:30] = True
        terrain[body], water[body] = 4, 32
        sources = [keeper(body, 36 * 64)]
        result = gate(terrain, water, sources, sea_mask=sea, sea_level=36)
        self.assertTrue(result["pass"], result)
        self.assertEqual(result["bodies"][0]["outlet"]["kind"], "receiving_sea")
        self.assertFalse(
            gate(terrain, water, sources, sea_mask=sea, sea_level=35)["pass"]
        )
        water[body] = 7
        self.assertFalse(
            gate(terrain, water, sources, sea_mask=sea, sea_level=36)["pass"]
        )

    def test_merged_oversized_cut_and_final_cut_violation_are_rejected(self):
        terrain, water, sources, _, body = self.valley()
        reference = terrain.copy()
        reference[body] += 81
        self.assertFalse(
            gate(terrain, water, sources, original_heightmap=reference)["pass"]
        )
        original = np.full((33, 65), 100 * 64, dtype=np.int32)
        mask = np.zeros_like(original, dtype=bool)
        mask[10:22, 1:45] = True
        original[mask] = 200 * 64
        proposal, reason = merged_proposal(original, mask, np.zeros_like(mask), True)
        self.assertIsNone(proposal)
        self.assertIn("80m", reason)

    def valley(self):
        terrain = np.full((33, 65), 44.0)
        water = np.zeros_like(terrain)
        upstream = np.zeros_like(terrain, dtype=bool)
        downstream = upstream.copy()
        upstream[10:22, 8:25] = True
        downstream[10:22, 26:45] = True
        terrain[upstream] = 8
        water[upstream] = 32
        terrain[downstream] = 4
        water[downstream] = 32
        terrain[10:22, 25] = 40
        return terrain, water, [keeper(downstream, 36 * 64)], upstream, downstream

    def test_synthetic_two_reach_valley_has_one_exact_weir_and_terminal_keeper(self):
        terrain, water, sources, _, _ = self.valley()
        before = terrain.copy(), water.copy()
        result = gate(terrain, water, sources)
        self.assertTrue(result["pass"], result)
        self.assertEqual(len(result["bodies"]), 2)
        self.assertEqual(
            [r["outlet"]["kind"] for r in result["bodies"]], ["weir", "closed_terminal"]
        )
        np.testing.assert_array_equal(before[0], terrain)
        np.testing.assert_array_equal(before[1], water)

    def test_low_bank_and_initial_water_above_crest_are_rejected(self):
        terrain, water, sources, _, _ = self.valley()
        terrain[9, 12] = 39
        result = gate(terrain, water, sources)
        self.assertFalse(result["pass"])
        self.assertTrue(result["bodies"][0]["reasons"])

    def test_mid_network_keeper_and_wrong_target_are_rejected(self):
        terrain, water, sources, upstream, _ = self.valley()
        sources += [keeper(upstream, 40 * 64)]
        self.assertFalse(gate(terrain, water, sources)["pass"])
        sources = sources[:1]
        sources[0]["target"] += 1 / 64
        self.assertFalse(gate(terrain, water, sources)["pass"])

    def test_shallow_or_narrow_water_is_not_exportable(self):
        terrain, water, sources, upstream, _ = self.valley()
        water[upstream] = 7
        self.assertFalse(gate(terrain, water, sources)["pass"])
        terrain, water, sources, _, _ = self.valley()
        water[10:22, 8:25] = 0
        water[10:14, 8:25] = 32
        self.assertFalse(gate(terrain, water, sources)["pass"])

    def test_regulated_dry_edge_crest_is_an_outlet_but_wet_edge_is_not(self):
        terrain = np.full((33, 65), 44.0)
        water = np.zeros_like(terrain)
        body = np.zeros_like(terrain, dtype=bool)
        body[10:22, 1:20] = True
        terrain[body] = 4
        water[body] = 32
        terrain[10:22, 0] = 36
        sources = [keeper(body, 36 * 64)]
        result = gate(terrain, water, sources)
        self.assertTrue(result["pass"], result)
        self.assertEqual(result["bodies"][0]["outlet"]["kind"], "regulated_map_edge")
        terrain[10:22, 0] = 4
        water[10:22, 0] = 32
        self.assertFalse(gate(terrain, water, sources)["pass"])

    def test_cut_only_merged_river_has_one_regulated_outlet(self):
        original = np.full((33, 65), 100 * 64, dtype=np.int32)
        mask = np.zeros_like(original, dtype=bool)
        mask[10:22, 1:45] = True
        proposal, reason = merged_proposal(original, mask, np.zeros_like(mask), True)
        self.assertIsNone(reason)
        terrain, water, sources = proposal
        self.assertTrue((terrain <= original).all())
        result = gate(terrain / 64, water / 64, sources)
        self.assertTrue(result["pass"], result)
        self.assertEqual(len(sources), 1)
        self.assertEqual(result["bodies"][0]["depth_min_m"], 32)

    def test_final_bank_change_drops_failed_body_and_its_upstream_not_hoping(self):
        terrain, water, sources, _, _ = self.valley()
        before = water.copy()
        terrain[9, 32] = 20
        result, kept_sources, dropped = drop_failed(terrain, water, sources)
        self.assertTrue(result["pass"])
        self.assertFalse(result["water"].any())
        self.assertEqual(kept_sources, [])
        self.assertEqual(len(dropped), 2)
        np.testing.assert_array_equal(water, before)


if __name__ == "__main__":
    unittest.main()
