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


def gate(
    final_heightmap,
    initial_water,
    sources,
    *,
    sea_mask=None,
    sea_level=None,
    original_heightmap=None,
):
    """Return pass/fail per body and the complete body list; never edit inputs.

    The first implementation admits zero head inflows, explicitly allowed by
    "at most one". A future nonzero inflow needs an independently justified
    sub-one-metre spill-head bound; encoded source settings are not discharge.
    """
    terrain = quantized(final_heightmap, "heightmap")
    water = quantized(initial_water, "water")
    if water.shape != terrain.shape:
        raise ValueError("Heightmap and water must have identical frames")
    sea = (
        np.zeros_like(water, dtype=bool)
        if sea_mask is None
        else np.asarray(sea_mask, dtype=bool)
    )
    if sea.shape != water.shape:
        raise ValueError("Sea exemption and water must have identical frames")
    sea_failures = []
    if sea.any():
        if sea_level is None or not math.isfinite(sea_level):
            raise ValueError("Sea exemption requires its captured level")
        if np.any((terrain + water)[sea & (water > 0)] != round(sea_level * Q)):
            sea_failures.append("sea_water_not_at_captured_sea_level")
    reference = (
        None
        if original_heightmap is None
        else quantized(original_heightmap, "original heightmap")
    )
    if reference is not None and reference.shape != water.shape:
        raise ValueError("Original heightmap has a different frame")
    cut_violations = (
        0
        if reference is None
        else int(np.count_nonzero((reference - terrain > 80 * Q) & ~sea))
    )
    wet = (water > 0) & ~sea
    labels, count = ndimage.label(wet, FOUR)
    heads = terrain + water
    boundary_terrain = terrain.copy()
    if sea.any():
        # A prescribed sea surface is a receiving boundary, not a dry low bed.
        boundary_terrain[sea] = np.maximum(boundary_terrain[sea], round(sea_level * Q))
    poured = priority_flood(boundary_terrain)
    edge = np.zeros_like(wet)
    edge[[0, -1], :] = True
    edge[:, [0, -1]] = True
    stages = {}
    bodies = []
    crest_domains = {}
    for identity, region in enumerate(ndimage.find_objects(labels), 1):
        r0, r1 = max(0, region[0].start - 6), min(wet.shape[0], region[0].stop + 6)
        c0, c1 = max(0, region[1].start - 6), min(wet.shape[1], region[1].stop + 6)
        box = np.s_[r0:r1, c0:c1]
        body = labels[box] == identity
        levels = np.unique(heads[box][body])
        stage = int(levels.min())
        stages[identity] = stage
        rim = ndimage.binary_dilation(body, EIGHT) & ~body
        low_rim = rim & (terrain[box] < stage + FREEBOARD_Q)
        sea_contact = rim & sea[box] & (water[box] > 0) & (heads[box] == stage)
        low_rim &= ~sea_contact
        crest = rim & ~wet[box] & (terrain[box] == stage)
        # A dry weir's receiver may lie outside this body's bounding box.
        # Full-grid connectivity, not the crop, defines the physical outlet.
        if stage not in crest_domains:
            crest_domains[stage] = ndimage.label(
                (water == 0) & (terrain == stage), EIGHT
            )[0]
        crest_labels = crest_domains[stage]
        crest_ids = [int(i) for i in np.unique(crest_labels[box][crest]) if i]
        crest_count = len(crest_ids)
        reasons = []
        if len(levels) != 1:
            reasons.append("surface_not_flat")
        if stage > 65535:
            reasons.append("surface_outside_native_target_range")
        if int(water[box][body].min()) < DEPTH_Q:
            reasons.append("depth_below_8m")
        if reference is not None:
            if np.any(terrain[box][body] > reference[box][body]):
                reasons.append("water_bed_would_require_fill")
            if np.any(reference[box][body] - terrain[box][body] > 80 * Q):
                reasons.append("inland_cut_exceeds_80m")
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
                contact = crest_labels == crest_ids[0]
                adjacent = ndimage.binary_dilation(contact, EIGHT)
                receivers = np.unique(labels[adjacent & wet])
                participants = [int(i) for i in receivers if i != identity]
                receivers, same_stage = [], []
                for participant in participants:
                    neighbor_levels = np.unique(heads[labels == participant])
                    if len(neighbor_levels) == 1 and neighbor_levels[0] == stage:
                        same_stage.append(participant)
                    else:
                        receivers.append(participant)
                sea_receiver = bool((adjacent & sea & (water > 0)).any())
                crest_nodes = np.argwhere(contact).tolist()
                if receivers and (contact & edge).any():
                    reasons.append("crest_has_both_receiving_reach_and_map_edge")
                elif not receivers and sea_receiver and round(sea_level * Q) < stage:
                    outlet = {
                        "kind": "sea_weir",
                        "receiver": None,
                        "crest_nodes": crest_nodes,
                    }
                elif len(receivers) == 1 and not sea_receiver:
                    receiver = receivers[0]
                    receiver_levels = np.unique(heads[labels == receiver])
                    if len(receiver_levels) != 1 or receiver_levels[0] >= stage:
                        reasons.append("weir_does_not_lead_to_one_lower_flat_reach")
                    outlet = {
                        "kind": "weir",
                        "receiver": receiver,
                        "crest_nodes": crest_nodes,
                        "same_stage_peer_reaches": same_stage,
                    }
                elif not receivers and (contact & edge).any():
                    outlet = {
                        "kind": "regulated_map_edge",
                        "receiver": None,
                        "crest_nodes": crest_nodes,
                    }
                else:
                    reasons.append("crest_has_no_unique_lower_reach_or_map_edge")
        elif sea_contact.any():
            outlet = {"kind": "receiving_sea", "receiver": None, "crest_nodes": []}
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
        "pass": not cut_violations
        and not sea_failures
        and not source_failures
        and all(body["pass"] for body in bodies),
        "bodies": bodies,
        "source_failures": source_failures,
        "sea": {
            "exempt_nodes": int((sea & (water > 0)).sum()),
            "surface_m": sea_level,
            "failures": sea_failures,
        },
        "cut_limit": {
            "verified": reference is not None,
            "maximum_m": 80,
            "violating_inland_nodes": cut_violations,
        },
        "width_definition": "Every wet vertex is supported by a complete 8x8-cell square; conservative 128m raster test.",
        "inflow_policy": "Zero head inflows in this increment; encoded settings are not discharge units.",
    }
