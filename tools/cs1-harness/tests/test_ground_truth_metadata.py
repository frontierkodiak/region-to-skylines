"""A water-contract label is not a geographic origin or a passing DEM check."""

import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cs1_harness.verdict import ground_truth


class GroundTruthMetadataTest(unittest.TestCase):
    def test_partial_water_contract_metadata_is_unverified_without_fetching(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            # Even an old cached success cannot qualify a different, origin-less input.
            (root / "ground-truth.json").write_text(json.dumps({"passed": True}))
            with patch("cs1_harness.groundtruth.check") as check:
                result = ground_truth(root, {}, {"ground_truth": {"frame": "source-selected water contracts"}})
            self.assertEqual(result["status"], "skip")
            self.assertIn("lat/lon", result["detail"])
            check.assert_not_called()

    def test_invalid_origins_cannot_reach_projection(self):
        cases = [
            True,
            "origin",
            {"lat": 0},
            {"lat": float("nan"), "lon": 0},
            {"lat": 91, "lon": 0},
            {"lat": 0, "lon": 181},
            {"lat": True, "lon": 0},
        ]
        for region in cases:
            with self.subTest(region=region), tempfile.TemporaryDirectory() as folder:
                self.assertEqual(ground_truth(Path(folder), {}, {"ground_truth": region})["status"], "skip")

    def test_valid_origin_still_runs_the_existing_dem_check(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "grids").mkdir()
            (root / "grids/t000-terrain.u16").touch()
            observed = {
                "passed": False,
                "orientation": "mirrored",
                "correlation": {"as is": 0.1, "mirrored": 0.9},
                "landmarks": [],
                "thresholds": {"min_correlation": 0.8, "min_margin": 0.1},
            }
            with patch("cs1_harness.groundtruth.check", return_value=observed) as check:
                result = ground_truth(root, {}, {"ground_truth": {"lat": 35.58, "lon": -82.55}})
            self.assertEqual(result["status"], "fail")
            check.assert_called_once()


if __name__ == "__main__":
    unittest.main()
