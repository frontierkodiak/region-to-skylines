"""Final-heightmap checks for the six quoted PL-1191 at-rest rules.

Arrays are north-first metres on the native grid. A keeper is not evidence of
external boundary physics: an edge outlet must have a dry crest at the surface.
"""

from heapq import heappop, heappush
import math

import numpy as np
from scipy import ndimage

Q = 64
DEPTH_Q = 8 * Q
FREEBOARD_Q = 2 * Q
WIDTH_CELLS = 8
FOUR = ndimage.generate_binary_structure(2, 1)
EIGHT = np.ones((3, 3), dtype=bool)


def quantized(values, name):
    array = np.asarray(values, dtype=float)
    if array.ndim != 2 or not array.size or not np.isfinite(array).all():
        raise ValueError(f"{name}: expected a finite two-dimensional grid")
    units = np.rint(array * Q)
    if np.max(np.abs(array * Q - units)) > 1e-6:
        raise ValueError(f"{name}: final serialized 1/64 m values required")
    if units.min() < 0 or units.max() > 65535:
        raise ValueError(f"{name}: outside uint16 range")
    return units.astype(np.int32)


def priority_flood(terrain_q):
    """Minimum four-adjacent pour elevation to an actual map-edge vertex."""
    terrain = np.asarray(terrain_q)
    height, width = terrain.shape
    flat = terrain.ravel().tolist()
    seen = bytearray(terrain.size)
    filled = flat.copy()
    heap = []
    for row in range(height):
        for col in (0, width - 1):
            index = row * width + col
            if not seen[index]:
                seen[index] = 1
                heappush(heap, (flat[index], index))
    for col in range(width):
        for row in (0, height - 1):
            index = row * width + col
            if not seen[index]:
                seen[index] = 1
                heappush(heap, (flat[index], index))
    while heap:
        level, index = heappop(heap)
        row, col = divmod(index, width)
        for dr, dc in ((-1, 0), (0, -1), (0, 1), (1, 0)):
            nr, nc = row + dr, col + dc
            if not (0 <= nr < height and 0 <= nc < width):
                continue
            neighbor = nr * width + nc
            if seen[neighbor]:
                continue
            seen[neighbor] = 1
            filled[neighbor] = max(level, flat[neighbor])
            heappush(heap, (filled[neighbor], neighbor))
    return np.asarray(filled, dtype=np.int32).reshape(terrain.shape)


def width_support(mask):
    """Every retained cell belongs to a complete 8-by-8 native-cell square."""
    padded = np.pad(np.asarray(mask, dtype=bool), WIDTH_CELLS)
    opened = ndimage.binary_opening(
        padded, structure=np.ones((WIDTH_CELLS, WIDTH_CELLS), dtype=bool)
    )
    return opened[WIDTH_CELLS:-WIDTH_CELLS, WIDTH_CELLS:-WIDTH_CELLS]


def source_cell(source, shape, spacing=16):
    x, _, z = source["position"]
    row = (shape[0] - 1) / 2 - float(z) / spacing
    col = (shape[1] - 1) / 2 + float(x) / spacing
    if not all(math.isfinite(v) for v in (row, col)):
        raise ValueError("nonfinite source position")
    if abs(row - round(row)) > 1e-6 or abs(col - round(col)) > 1e-6:
        raise ValueError("source is not on an exact native vertex")
    row, col = round(row), round(col)
    if not (0 <= row < shape[0] and 0 <= col < shape[1]):
        raise ValueError("source is outside the map")
    return row, col


def gate(final_heightmap, initial_water, sources):
    """Return pass/fail per body and the complete body list; never edit inputs.

    The first implementation admits zero head inflows, explicitly allowed by
    "at most one". A future nonzero inflow needs an independently justified
    sub-one-metre spill-head bound; encoded source settings are not discharge.
    """
    terrain = quantized(final_heightmap, "heightmap")
    water = quantized(initial_water, "water")
    if water.shape != terrain.shape:
        raise ValueError("Heightmap and water must have identical frames")
    wet = water > 0
    labels, count = ndimage.label(wet, FOUR)
    heads = terrain + water
    poured = priority_flood(terrain)
    edge = np.zeros_like(wet)
    edge[[0, -1], :] = True
    edge[:, [0, -1]] = True
    stages = {}
    bodies = []
    for identity, region in enumerate(ndimage.find_objects(labels), 1):
        r0, r1 = max(0, region[0].start - 2), min(wet.shape[0], region[0].stop + 2)
        c0, c1 = max(0, region[1].start - 2), min(wet.shape[1], region[1].stop + 2)
        box = np.s_[r0:r1, c0:c1]
        body = labels[box] == identity
        levels = np.unique(heads[box][body])
        stage = int(levels.min())
        stages[identity] = stage
        rim = ndimage.binary_dilation(body, EIGHT) & ~body
        low_rim = rim & (terrain[box] < stage + FREEBOARD_Q)
        crest = rim & ~wet[box] & (terrain[box] == stage)
        crest_labels, crest_count = ndimage.label(crest, EIGHT)
        reasons = []
        if len(levels) != 1:
            reasons.append("surface_not_flat")
        if stage > 65535:
            reasons.append("surface_outside_native_target_range")
        if int(water[box][body].min()) < DEPTH_Q:
            reasons.append("depth_below_8m")
        if (body & ~width_support(body)).any():
            reasons.append("width_below_128m_square_support")
        if (body & edge[box]).any():
            reasons.append("wet_map_edge_has_no_resting_crest")
        if int(poured[box][body].min()) < stage:
            reasons.append("initial_surface_above_priority_flood_pour")
        outlet = {"kind": "closed_terminal", "receiver": None, "crest_nodes": []}
        if low_rim.any():
            if crest_count != 1 or (low_rim & ~crest).any():
                reasons.append("rim_below_surface_plus_2m_outside_one_exact_crest")
            else:
                contact = crest_labels == 1
                adjacent = ndimage.binary_dilation(contact, EIGHT)
                receivers = np.unique(labels[box][adjacent & wet[box]])
                receivers = [int(i) for i in receivers if i != identity]
                crest_nodes = (np.argwhere(contact) + [r0, c0]).tolist()
                if receivers and (contact & edge[box]).any():
                    reasons.append("crest_has_both_receiving_reach_and_map_edge")
                elif len(receivers) == 1:
                    receiver = receivers[0]
                    receiver_levels = np.unique(heads[labels == receiver])
                    if len(receiver_levels) != 1 or receiver_levels[0] >= stage:
                        reasons.append("weir_does_not_lead_to_one_lower_flat_reach")
                    outlet = {
                        "kind": "weir",
                        "receiver": receiver,
                        "crest_nodes": crest_nodes,
                    }
                elif not receivers and (contact & edge[box]).any():
                    outlet = {
                        "kind": "regulated_map_edge",
                        "receiver": None,
                        "crest_nodes": crest_nodes,
                    }
                else:
                    reasons.append("crest_has_no_unique_lower_reach_or_map_edge")
        elif int(poured[box][body].min()) < stage + FREEBOARD_Q:
            reasons.append("closed_reach_priority_flood_freeboard_below_2m")
        bodies.append(
            {
                "id": identity,
                "pass": False,
                "reasons": reasons,
                "nodes": int(body.sum()),
                "surface_m": stage / Q,
                "depth_min_m": int(water[box][body].min()) / Q,
                "depth_max_m": int(water[box][body].max()) / Q,
                "priority_flood_pour_min_m": int(poured[box][body].min()) / Q,
                "rim_min_m": int(terrain[box][rim].min()) / Q if rim.any() else None,
                "bbox_row_col": [
                    [region[0].start, region[1].start],
                    [region[0].stop - 1, region[1].stop - 1],
                ],
                "first_wet_row_col": (np.argwhere(body)[0] + [r0, c0]).tolist(),
                "outlet": outlet,
                "sources": [],
            }
        )
    by_id = {row["id"]: row for row in bodies}
    source_failures = []
    for index, source in enumerate(sources):
        identity = None
        try:
            row, col = source_cell(source, wet.shape)
            identity = int(labels[row, col])
            if not identity:
                raise ValueError("source is outside initialized water")
            target = float(source["target"]) * Q
            if not math.isfinite(target) or abs(target - round(target)) > 1e-6:
                raise ValueError("source target is not a native quantum")
            if round(target) != stages[identity]:
                raise ValueError("source target differs from reach surface")
            rates = [
                float(source["capacity"]),
                float(source.get("output_capacity", source["capacity"])),
            ]
            if (
                not all(math.isfinite(rate) and 0 <= rate <= 1 for rate in rates)
                or rates[0] <= 0
            ):
                raise ValueError("invalid source setting")
            by_id[identity]["sources"].append(index)
            if source.get("role") != "level-keeper":
                raise ValueError(
                    "nonzero head inflow has no qualified sub-1m spill-head bound"
                )
            if by_id[identity]["outlet"]["kind"] == "weir":
                raise ValueError("mid-network source with output cap")
        except (ValueError, KeyError, TypeError, IndexError) as error:
            source_failures.append({"source": index, "reason": str(error)})
            if identity in by_id:
                by_id[identity]["reasons"].append("source_contract_failure")
    for body in bodies:
        expected = 0 if body["outlet"]["kind"] == "weir" else 1
        if len(body["sources"]) != expected:
            body["reasons"].append(
                "terminal_needs_one_keeper_and_nonterminal_needs_none"
            )
        body["total_head_inflow_setting"] = 0
        body["pass"] = not body["reasons"]
    return {
        "pass": not source_failures and all(body["pass"] for body in bodies),
        "bodies": bodies,
        "source_failures": source_failures,
        "width_definition": "Every wet vertex is supported by a complete 8x8-cell square; conservative 128m raster test.",
        "inflow_policy": "Zero head inflows in this increment; encoded settings are not discharge units.",
    }
