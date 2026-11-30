"""Cut-only flat reaches and independently checked resting initialization."""

from collections import deque

import numpy as np
from scipy import ndimage

from at_rest_gate import EIGHT, FOUR, Q, gate, source_cell, width_support
from prepare import pixel
from stock_water import raster
from surface_water import surface_geometry

SPACING = 16
REACH_CELLS = 32
DESIGN_DEPTH_Q = 32 * Q
KEEPER_SETTING = 128 / 65535


def keeper(mask, stage_q):
    distance = ndimage.distance_transform_edt(mask)
    row, col = np.unravel_index(np.argmax(distance), mask.shape)
    return {
        "name": "at-rest terminal level keeper",
        "class": "lake",
        "role": "level-keeper",
        "position": [
            (col - (mask.shape[1] - 1) / 2) * SPACING,
            0,
            ((mask.shape[0] - 1) / 2 - row) * SPACING,
        ],
        "target": stage_q / Q,
        "capacity": KEEPER_SETTING,
        "output_capacity": KEEPER_SETTING,
    }


def edge_crest(mask, original):
    edge = np.zeros_like(mask)
    edge[[0, -1], :] = True
    edge[:, [0, -1]] = True
    contacts = ndimage.binary_dilation(mask, FOUR) & edge
    labels, count = ndimage.label(contacts, EIGHT)
    if not count:
        return np.zeros_like(mask)
    best = min(range(1, count + 1), key=lambda i: (int(original[labels == i].min()), i))
    return labels == best


def stage_cap(mask, original):
    rim = ndimage.binary_dilation(mask, EIGHT) & ~mask
    return min(65535, int(original[rim].min()) - 2 * Q) if rim.any() else -1


def carve(original, mask, stage_q, terrain, water):
    terrain[mask] = np.minimum(original[mask], max(0, stage_q - DESIGN_DEPTH_Q))
    water[mask] = stage_q - terrain[mask]


def reach_proposal(original, mask, lake, wants_edge):
    """Geodesic 512m bands; exact dry crests separate unequal surfaces."""
    crest_edge = edge_crest(mask, original) if wants_edge else np.zeros_like(mask)
    if wants_edge and not crest_edge.any():
        return None, "no_literal_mapped_edge_contact"
    if not wants_edge and not (mask & lake).any():
        return None, "no_mapped_lake_or_edge_terminal"
    seed = mask & ndimage.binary_dilation(crest_edge, FOUR) if wants_edge else mask
    indices = np.flatnonzero(seed)
    start = min(indices, key=lambda i: (int(original.ravel()[i]), int(i)))
    distance = np.full(mask.shape, -1, dtype=np.int32)
    distance.ravel()[start] = 0
    queue = deque([int(start)])
    width = mask.shape[1]
    while queue:
        current = queue.popleft()
        r, c = divmod(current, width)
        for dr, dc in ((-1, 0), (0, -1), (0, 1), (1, 0)):
            nr, nc = r + dr, c + dc
            if (
                0 <= nr < mask.shape[0]
                and 0 <= nc < width
                and mask[nr, nc]
                and distance[nr, nc] < 0
            ):
                distance[nr, nc] = distance[r, c] + 1
                queue.append(nr * width + nc)
    if (distance[mask] < 0).any():
        return None, "disconnected_four_adjacent_domain"
    shells = mask & (distance >= REACH_CELLS) & (distance % REACH_CELLS == 0)
    labels = np.zeros_like(distance)
    levels = {}
    masks = {}
    for band in range(int(distance[mask].max()) // REACH_CELLS + 1):
        local, count = ndimage.label(
            mask & ~shells & (distance // REACH_CELLS == band), FOUR
        )
        for identity in range(1, count + 1):
            body = width_support(local == identity)
            if not body.any():
                continue
            key = len(masks) + 1
            labels[body] = key
            masks[key] = body
            levels[key] = band
    if not masks:
        return None, "no_128m_reach"
    shell_labels, shell_count = ndimage.label(shells, EIGHT)
    outgoing, crests = {}, {}
    for identity in range(1, shell_count + 1):
        contact = shell_labels == identity
        neighbors = [
            int(i)
            for i in np.unique(labels[ndimage.binary_dilation(contact, EIGHT)])
            if i
        ]
        if len(neighbors) != 2:
            return None, "weir_has_ambiguous_reach_incidence"
        upstream, downstream = sorted(neighbors, key=lambda i: levels[i], reverse=True)
        if levels[upstream] <= levels[downstream] or upstream in outgoing:
            return None, "reach_has_multiple_or_non_descending_outlets"
        outgoing[upstream] = downstream
        crests[upstream] = contact
    terminals = [key for key in masks if key not in outgoing]
    if len(terminals) != 1:
        return None, "reach_chain_has_multiple_unconnected_terminals"
    terminal = terminals[0]
    stages = {key: stage_cap(body, original) for key, body in masks.items()}
    for key in sorted(masks, key=lambda i: levels[i], reverse=True):
        if key in outgoing:
            parent = outgoing[key]
            stages[parent] = min(stages[parent], stages[key] - 2 * Q)
    if min(stages.values()) < 8 * Q:
        return None, "descending_stages_leave_insufficient_native_depth"
    terrain = original.copy()
    water = np.zeros_like(original)
    for key, body in masks.items():
        carve(original, body, stages[key], terrain, water)
        if key in crests:
            if (original[crests[key]] < stages[key]).any():
                return None, "weir_would_require_fill"
            terrain[crests[key]] = stages[key]
    if wants_edge:
        crest_edge = edge_crest(masks[terminal], original)
        if not crest_edge.any():
            return None, "terminal_reach_does_not_meet_literal_edge_crest"
        terrain[crest_edge] = stages[terminal]
    return (terrain, water, [keeper(masks[terminal], stages[terminal])]), None


def merged_proposal(original, mask, lake, wants_edge):
    crest = edge_crest(mask, original) if wants_edge else np.zeros_like(mask)
    if wants_edge and not crest.any():
        return None, "no_literal_edge_crest"
    if not wants_edge and not (mask & lake).any():
        return None, "no_mapped_lake_or_edge_terminal"
    stage = stage_cap(mask, original)
    if stage < 8 * Q:
        return None, "surface_below_8m_native_floor"
    terrain, water = original.copy(), np.zeros_like(original)
    carve(original, mask, stage, terrain, water)
    terrain[crest] = stage
    return (terrain, water, [keeper(mask, stage)]), None


def _river_length(geometry, water):
    """Unique clipped native-grid source edges; not surveyed arc length."""
    edges = {"rivers": set(), "streams": set()}
    height, width = water.shape
    for field in edges:
        for feature in geometry.get(field, []):
            points = [pixel(geometry["sq"], point) for point in feature.get("pts", [])]
            for a, b in zip(points, points[1:]):
                a, b = np.asarray(a, float), np.asarray(b, float)
                count = int(np.ceil(np.linalg.norm(b - a) * 2)) + 1
                # Clip the source segment first; no sampling of a huge outside leg.
                delta = b - a
                low, high = 0.0, 1.0
                for axis, maximum in ((0, width - 1), (1, height - 1)):
                    if delta[axis] == 0:
                        if not 0 <= a[axis] <= maximum:
                            high = -1
                            break
                    else:
                        u, v = (
                            (0 - a[axis]) / delta[axis],
                            (maximum - a[axis]) / delta[axis],
                        )
                        low, high = max(low, min(u, v)), min(high, max(u, v))
                if low > high:
                    continue
                aa, bb = a + low * delta, a + high * delta
                count = int(np.ceil(np.linalg.norm(bb - aa) * 2)) + 1
                samples = np.rint(
                    aa + np.linspace(0, 1, count)[:, None] * (bb - aa)
                ).astype(int)
                previous = None
                for col, row in samples:
                    current = int(row * width + col)
                    if previous is not None and previous != current:
                        edges[field].add(tuple(sorted((previous, current))))
                    previous = current
    result = {}
    for name, values in [
        ("rivers", edges["rivers"]),
        ("rivers_and_streams", edges["rivers"] | edges["streams"]),
    ]:
        total, kept = 0.0, 0.0
        for a, b in values:
            ar, ac = divmod(a, width)
            br, bc = divmod(b, width)
            length = SPACING * np.hypot(br - ar, bc - ac)
            total += length
            if water[ar, ac] > 0 and water[br, bc] > 0:
                kept += length
        result[name] = {
            "mapped_m": float(total),
            "water_m": float(kept),
            "fraction": float(kept / total) if total else None,
        }
    result["definition"] = (
        "Unique undirected 16m-grid edges from all captured surface line rows; both endpoint cells must remain water. Raster length proxy, not surveyed or name-merged geography."
    )
    return result


def hydrology(ground, banks, geometry):
    geometry, classification = surface_geometry(geometry)
    original = np.rint(np.asarray(ground) * Q).clip(0, 65535).astype(np.int32)
    lakes = raster(geometry["sq"], geometry.get("lakes", []), True)
    river = raster(geometry["sq"], geometry.get("riverAreas", []), True)
    # Gameplay water may widen captured major rivers; this is an authored
    # 144m corridor, not a claim that the mapped channel is naturally that wide.
    major_axis = raster(geometry["sq"], geometry.get("rivers", []))
    river |= ndimage.binary_dilation(major_axis, np.ones((9, 9), dtype=bool))
    ocean = raster(geometry["sq"], geometry.get("oceans", []), True)
    lines = raster(
        geometry["sq"], geometry.get("rivers", []) + geometry.get("streams", [])
    )
    base = original.copy()
    dry_valley = lines & ~(river | lakes | ocean)
    base[dry_valley] = np.maximum(0, base[dry_valley] - int(3.5 * Q))
    supported = width_support((river | lakes) & ~ocean)
    supported[[0, -1], :] = False
    supported[:, [0, -1]] = False
    labels, count = ndimage.label(supported, FOUR)
    terrain, water = base.copy(), np.zeros_like(base)
    sources, records, proposals = [], [], {}
    raw_edge = np.zeros_like(supported)
    raw_edge[[0, -1], :] = True
    raw_edge[:, [0, -1]] = True
    for identity in range(1, count + 1):
        mask = labels == identity
        # Width support can be lost when clearing the map-edge row.
        mask = width_support(mask)
        wants_edge = bool(
            (ndimage.binary_dilation(mask, FOUR) & raw_edge & (river | lakes)).any()
        )
        proposal, reason = (
            reach_proposal(base, mask, lakes, wants_edge)
            if mask.any()
            else (None, "width_below_128m")
        )
        record = {
            "component": identity,
            "mapped_nodes": int((labels == identity).sum()),
            "initial_reach_refusal": reason,
        }
        if proposal is None and mask.any():
            proposal, merge_reason = merged_proposal(base, mask, lakes, wants_edge)
            record["merged"] = True
            record["merge_refusal"] = merge_reason
        else:
            record["merged"] = False
        records.append(record)
        if proposal is None:
            record.update(
                disposition="dropped", reason=record.get("merge_refusal") or reason
            )
            continue
        proposals[identity] = (mask, wants_edge)
        t, w, ss = proposal
        changed = (t != base) | (w > 0)
        terrain[changed], water[changed] = t[changed], w[changed]
        sources.extend([dict(s, component=identity) for s in ss])
        record["disposition"] = "proposed"
    first = gate(terrain / Q, water / Q, sources)
    failed = {
        int(labels[tuple(body["first_wet_row_col"])])
        for body in first["bodies"]
        if not body["pass"]
    }
    for error in first["source_failures"]:
        failed.add(sources[error["source"]]["component"])
    for identity in sorted(failed):
        if identity not in proposals:
            continue
        mask, wants_edge = proposals[identity]
        reset = ndimage.binary_dilation(mask, EIGHT)
        terrain[reset], water[reset] = base[reset], 0
        sources = [s for s in sources if s["component"] != identity]
        proposal, reason = merged_proposal(base, mask, lakes, wants_edge)
        record = records[identity - 1]
        record["merged"] = True
        record["first_gate_refusals"] = [
            body["reasons"]
            for body in first["bodies"]
            if int(labels[tuple(body["first_wet_row_col"])]) == identity
            and not body["pass"]
        ]
        if proposal is None:
            record.update(disposition="dropped", reason=reason)
        else:
            t, w, ss = proposal
            changed = (t != base) | (w > 0)
            terrain[changed], water[changed] = t[changed], w[changed]
            sources.extend([dict(s, component=identity) for s in ss])
    final, sources, dropped = drop_failed(terrain / Q, water / Q, sources)
    water = np.rint(final.pop("water") * Q).astype(np.int32)
    for row in dropped:
        owner = int(labels[tuple(row["first_wet_row_col"])])
        if owner:
            records[owner - 1].update(disposition="dropped", reason=row["reasons"])
    for record in records:
        if record["disposition"] == "proposed":
            record["disposition"] = (
                "kept"
                if (water[labels == record["component"]] > 0).any()
                else "dropped"
            )
    assert np.all(terrain <= original), "At-rest water must be cut-only"
    ground[:] = terrain / Q
    samples = {}
    for field in ("rivers", "streams"):
        for index, feature in enumerate(geometry.get(field, [])):
            coordinates = [
                pixel(geometry["sq"], point) for point in feature.get("pts", [])
            ]
            samples[f"{feature.get('name') or 'unnamed'} [{field}] #{index}"] = [
                [float(x * 16 - 8640), 0, float(8640 - y * 16)]
                for x, y in coordinates
                if 0 <= x < ground.shape[1] and 0 <= y < ground.shape[0]
            ]
    return water / Q, {
        "sources": sources,
        "samples": samples,
        "rivers": [],
        "sea_level_m": 0.0,
        "construction": "at-rest-v1",
        "surface_water_classification": classification,
        "at_rest_gate": final,
        "at_rest_candidates": records,
        "mapped_river_length": _river_length(geometry, water),
        "narrow_dry_valley_nodes": int(dry_valley.sum()),
        "unbounded_ocean_nodes_dropped": int(ocean.sum()),
        "width_excluded_mapped_nodes": int(((river | lakes) & ~supported).sum()),
        "water_max_cut_m": float((original - terrain).max() / Q),
        "water_max_raise_m": 0,
        "starting_water": "No automatic reservoir; only final-gated reaches and lakes.",
    }


def drop_failed(ground, depth, sources):
    """Rule6 closure: drop failing water, then recheck its possible upstreams."""
    water = np.asarray(depth).copy()
    sources = list(sources)
    dropped = []
    while True:
        checked = gate(ground, water, sources)
        if checked["pass"]:
            checked["water"] = water
            return checked, sources, dropped
        current, _ = ndimage.label(water > 0, FOUR)
        bad = [row for row in checked["bodies"] if not row["pass"]]
        for row in bad:
            water[current == row["id"]] = 0
            dropped.append(row)
        failed_sources = {row["source"] for row in checked["source_failures"]}
        sources = [
            s
            for i, s in enumerate(sources)
            if i not in failed_sources and water[source_cell(s, water.shape)] > 0
        ]
        if not bad and not failed_sources:
            raise ValueError("At-rest gate failed without a removable body/source")
