"""Nonshipping six-basin experiment; no geographic or holdout inputs."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
SIZE = 1081
Q = 64


def arrays():
    """Two fixed areas, three source conditions; identical 32 m water columns."""
    terrain = np.full((SIZE, SIZE), 110 * Q, dtype="<u2")
    water = np.zeros_like(terrain)
    labels = np.zeros((SIZE, SIZE), dtype="<u2")
    bodies, sources, points = [], [], []
    for row, width in [(250, 64), (830, 8)]:
        for col, treatment in [(250, "none"), (540, "weak128"), (830, "stock65535")]:
            identity = len(bodies) + 1
            lo_r, lo_c = row - width // 2, col - width // 2
            cells = np.s_[lo_r : lo_r + width, lo_c : lo_c + width]
            terrain[cells], water[cells], labels[cells] = 68 * Q, 32 * Q, identity
            control = None
            if treatment != "none":
                control = len(sources) + 1
                output = 128 if treatment == "weak128" else 65535
                sources.append(
                    {
                        "name": f"diagnostic:{identity}:{treatment}",
                        "position": [col * 16 - 8640, 68, row * 16 - 8640],
                        "target": 100,
                        "capacity": 128 / 65535,
                        "output_capacity": output / 65535,
                    }
                )
            bodies.append(
                {
                    "id": identity,
                    "width_cells": width,
                    "cells": width * width,
                    "treatment": treatment,
                    "control_id": control,
                    "row_start": lo_r,
                    "col_start": lo_c,
                    "surface_q": 100 * Q,
                    "bed_q": 68 * Q,
                    "rim_q": 110 * Q,
                    "initial_depth_q": 32 * Q,
                }
            )
            # Geometry-selected API points, plus complete full-grid observations.
            for dr in [-width // 2 - 1, -width // 2, 0, width // 2 - 1, width // 2]:
                for dc in [-width // 2 - 1, -width // 2, 0, width // 2 - 1, width // 2]:
                    points.append(
                        {
                            "name": f"basin:{identity}:{dr}:{dc}",
                            "x": (col + dc) * 16 - 8640,
                            "z": (row + dr) * 16 - 8640,
                            "required": bool(labels[row + dr, col + dc] == identity),
                        }
                    )
    return terrain, water, labels, bodies, sources, points


def prepare(output):
    from crp import write_map
    from soak import panel_expectations

    if output.exists():
        raise ValueError("Use a fresh experiment directory")
    output.mkdir(parents=True)
    terrain, water, labels, bodies, sources, points = arrays()
    terrain.tofile(output / "terrain.u16")
    water.tofile(output / "water.u16")
    labels.tofile(output / "body-labels.u16")
    descriptor = json.loads((ROOT / "templates/native-corridors.json").read_text())
    hydro = {
        "map_id": "PL1191-closed-basin-sink-v1",
        "start_tile": 12,
        "sea_level_m": 0,
        "sources": sources,
        "construction": "experimental-closed-basin-sink-v1",
        "node_positions": {
            str(node["id"]): node["position"] for node in descriptor["nodes"]
        },
    }
    (output / "hydrology.json").write_text(json.dumps(hydro, indent=2) + "\n")
    crp = output / (hydro["map_id"] + ".crp")
    result = write_map(
        ROOT / "templates/native-corridors.crp",
        ROOT / "templates/native-corridors.json",
        output / "terrain.u16",
        output / "water.u16",
        output / "hydrology.json",
        crp,
    )
    probe = {
        "points": points,
        "paths": [],
        "views": [
            {"name": "six-basins", "x": 0, "z": 0, "size": 9000, "yaw": 0, "pitch": 85}
        ],
        "new_game_panel": panel_expectations(crp),
        "synthetic_scope": "No geographic ground_truth or region is claimed",
    }
    (output / "probes.json").write_text(json.dumps(probe, indent=2) + "\n")
    (output / "bodies.json").write_text(json.dumps(bodies, indent=2) + "\n")
    (output / "generation.json").write_text(json.dumps(result, indent=2) + "\n")


def analyze(prepared, run, output):
    if output.exists():
        raise ValueError("Use fresh analysis output")
    rows = [
        json.loads(line) for line in (run / "timeline.jsonl").read_text().splitlines()
    ]
    snapshots = [r for r in rows if r["kind"] == "water_study_snapshot"]
    if not snapshots or not snapshots[-1]["final"]:
        raise ValueError("Complete native snapshot cohort is required")
    labels = np.fromfile(prepared / "body-labels.u16", "<u2").reshape(SIZE, SIZE)
    bodies = json.loads((prepared / "bodies.json").read_text())
    initial = None
    initial_floor = None
    planned_depth = np.fromfile(prepared / "water.u16", "<u2").reshape(SIZE, SIZE)
    planned_floor = np.fromfile(prepared / "terrain.u16", "<u2").reshape(SIZE, SIZE)
    controls = json.loads((prepared / "hydrology.json").read_text())["sources"]
    initial_checks = {}
    trace = []
    for snapshot in snapshots:
        values = {}
        for key in ["water", "water-ground", "water-ground-target"]:
            spec = snapshot["files"][key]
            path = run / "grids" / Path(spec["path"]).name
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != spec["sha256"]:
                raise ValueError("Snapshot hash mismatch")
            values[key] = np.frombuffer(raw, "<u2").reshape(SIZE, SIZE)
        water, floor = values["water"], values["water-ground"]
        if initial is None:
            initial, initial_floor = water.copy(), floor.copy()
            initial_checks = {
                "depth_mismatch_cells": int(np.count_nonzero(water != planned_depth)),
                "floor_mismatch_cells": int(np.count_nonzero(floor != planned_floor)),
            }
        if len(snapshot["sources"]) != len(controls):
            raise ValueError("Native control count differs from frozen experiment")
        for index, (actual, expected) in enumerate(
            zip(snapshot["sources"], controls), 1
        ):
            identity = {
                "id": index,
                "type": 1,
                "target_fixed": 100 * Q,
                "input_rate": 128,
                "output_rate": round(expected["output_capacity"] * 65535),
                "input_position": expected["position"],
                "output_position": expected["position"],
            }
            if any(actual[key] != value for key, value in identity.items()):
                raise ValueError("Native control identity changed")
        for body in bodies:
            selected = labels == body["id"]
            rim = ndimage.binary_dilation(selected, np.ones((3, 3))) & ~selected
            change = water[selected].astype(np.int32) - initial[selected].astype(
                np.int32
            )
            trace.append(
                {
                    "id": body["id"],
                    "treatment": body["treatment"],
                    "cells": body["cells"],
                    "sequence": snapshot["sequence"],
                    "game_minute": snapshot["trigger_game_minute"],
                    "depth_sum_q": int(water[selected].sum(dtype=np.uint64)),
                    "mean_depth_change_m": float(change.mean() / Q),
                    "depth_change_min_max_q": [int(change.min()), int(change.max())],
                    "dry_cells": int(np.count_nonzero(water[selected] == 0)),
                    "floor_changed_cells": int(
                        np.count_nonzero(floor[selected] != initial_floor[selected])
                    ),
                    "rim_min_m": int(floor[rim].min()) / Q,
                    "wet_outside_body_union": int(
                        np.count_nonzero((labels == 0) & (water > 0))
                    ),
                }
            )
    output.mkdir(parents=True)
    result = {
        "bodies": bodies,
        "initial_checks": initial_checks,
        "trace": trace,
        "snapshots": len(snapshots),
        "missed_slots": [s["missed_slots"] for s in snapshots],
        "limits": "Regulator rate and footprint are coupled; counters are not integrated flux. No geographic admission or exclusive evaporation claim.",
    }
    (output / "result.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("prepare").add_argument("output", type=Path)
    check = sub.add_parser("analyze")
    for name in ["prepared", "run", "output"]:
        check.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.output)
    else:
        analyze(args.prepared, args.run, args.output)
