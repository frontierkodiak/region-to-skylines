"""Cut-only flat reaches and independently checked resting initialization."""

from collections import deque

import numpy as np
from scipy import ndimage

from at_rest_gate import EIGHT, FOUR, Q, gate, source_cell, width_support
from prepare import pixel
from stock_water import raster
from surface_water import surface_geometry

SPACING = 16
MIN_REACH_CELLS = 32
MAX_REACH_CELLS = 256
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


def edge_crest(mask, original, stage_q=None):
    edge = np.zeros_like(mask)
    edge[[0, -1], :] = True
    edge[:, [0, -1]] = True
    contacts = ndimage.binary_dilation(mask, FOUR) & edge
    if stage_q is not None:
        contacts &= (original >= stage_q) & (original - stage_q <= 80 * Q)
    labels, count = ndimage.label(contacts, EIGHT)
    if not count:
        return np.zeros_like(mask)
    best = min(range(1, count + 1), key=lambda i: (int(original[labels == i].min()), i))
    return labels == best


def stage_cap(mask, original):
    rim = ndimage.binary_dilation(mask, EIGHT) & ~mask
    return min(65535, int(original[rim].min()) - 2 * Q) if rim.any() else -1


def carve(original, mask, stage_q, terrain, water):
    terrain[mask] = np.maximum(
        original[mask] - 80 * Q,
        np.minimum(original[mask], max(0, stage_q - DESIGN_DEPTH_Q)),
    )
    water[mask] = stage_q - terrain[mask]


def reach_proposal(original, mask, lake, wants_edge, sea=None, sea_stage=None):
    """Terrain-split reaches, joined by two-cell dry weirs."""
    sea = np.zeros_like(mask) if sea is None else sea
    crest_edge = edge_crest(mask, original) if wants_edge else np.zeros_like(mask)
    sea_contact = mask & ndimage.binary_dilation(sea, EIGHT)
    if wants_edge:
        seed = mask & ndimage.binary_dilation(crest_edge, FOUR)
    elif sea_contact.any():
        seed = sea_contact
    else:
        seed = mask & lake
    if not seed.any():
        return None, "no_mapped_lake_sea_or_edge_terminal"
    distance = np.full(mask.shape, -1, dtype=np.int32)
    distance[seed] = 0
    queue = deque(map(int, np.flatnonzero(seed)))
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
    # Start with long flat reaches; split relief that cannot fit the desired
    # 32m depth +2m freeboard inside an80m cut budget. Minimum32 graph hops
    # leave room for an8x8 square even across a diagonal two-cell weir.
    intervals = []

    def split(start, stop):
        part = mask & (distance >= start) & (distance < stop)
        relief = np.ptp(original[part]) if part.any() else 0
        middle = ((start + stop) // 2 // MIN_REACH_CELLS) * MIN_REACH_CELLS
        if (
            relief > (80 - 32 - 2) * Q
            and middle - start >= MIN_REACH_CELLS
            and stop - middle >= MIN_REACH_CELLS
        ):
            split(start, middle)
            split(middle, stop)
        else:
            intervals.append((start, stop))

    end = int(distance[mask].max()) + 1
    for start in range(0, end, MAX_REACH_CELLS):
        split(start, min(end, start + MAX_REACH_CELLS))
    band_map = np.full(mask.shape, -1, dtype=np.int32)
    shells = np.zeros_like(mask)
    for band, (start, stop) in enumerate(intervals):
        band_map[mask & (distance >= start) & (distance < stop)] = band
        if start:
            shells |= mask & (distance >= start) & (distance < start + 2)
    labels = np.zeros_like(distance)
    levels, masks = {}, {}
    for band in range(len(intervals)):
        local, count = ndimage.label(mask & ~shells & (band_map == band), FOUR)
        for identity in range(1, count + 1):
            body = width_support(local == identity)
            if not body.any():
                continue
            key = len(masks) + 1
            labels[body] = key
            masks[key], levels[key] = body, band
    if not masks:
        return None, "no_128m_reach"
    outgoing, crests, groups = {}, {}, []
    shell_labels, shell_count = ndimage.label(shells, EIGHT)
    for identity in range(1, shell_count + 1):
        contact = shell_labels == identity
        neighbors = [
            int(i)
            for i in np.unique(labels[ndimage.binary_dilation(contact, EIGHT)])
            if i
        ]
        if not neighbors:
            continue
        lowest = min(levels[i] for i in neighbors)
        receivers = [i for i in neighbors if levels[i] == lowest]
        upstreams = [i for i in neighbors if levels[i] == lowest + 1]
        if len(receivers) != 1 or not upstreams:
            continue
        groups.append(upstreams)
        for upstream in upstreams:
            if upstream in outgoing:
                return None, "reach_has_multiple_outlets"
            outgoing[upstream] = receivers[0]
            crests[upstream] = contact
    terminals = [i for i in masks if levels[i] == 0]
    if len(terminals) != 1:
        return None, "terminal_width_or_identity_unresolved"
    terminal = terminals[0]
    stages = {}
    for key, body in masks.items():
        rim = ndimage.binary_dilation(body, EIGHT) & ~body & ~sea
        stages[key] = min(65535, int(original[rim].min()) - 2 * Q) if rim.any() else -1
        if key in crests:
            stages[key] = min(stages[key], int(original[crests[key]].min()))
    minimum = {}
    for key, body in masks.items():
        minimum[key] = max(8 * Q, int(original[body].max()) - 72 * Q)
        if key in crests:
            minimum[key] = max(minimum[key], int(original[crests[key]].max()) - 80 * Q)
    if wants_edge:
        minimum[terminal] = max(
            minimum[terminal], int(original[crest_edge].min()) - 80 * Q
        )
    pinned_sea = bool(sea_contact.any() and not wants_edge)
    if pinned_sea:
        if stages[terminal] < sea_stage:
            return None, "sea_level_above_terminal_lateral_bank_cap"
        stages[terminal] = sea_stage
    # Equal-head branches sharing one dry crest form one stage variable.
    # An infeasible upper class must not lower/erase a feasible terminal.
    class_for = {key: key for key in masks}
    for group in groups:
        for key in group:
            class_for[key] = min(group)
    members = {}
    for key in masks:
        members.setdefault(class_for[key], []).append(key)
    upper = {group: min(stages[key] for key in keys) for group, keys in members.items()}
    lower = {
        group: max(minimum[key] for key in keys) for group, keys in members.items()
    }
    parent = {}
    for group, keys in members.items():
        receivers = {class_for[outgoing[key]] for key in keys if key in outgoing}
        if len(receivers) == 1:
            parent[group] = receivers.pop()
    root = class_for[terminal]
    heights = upper.copy()
    admitted = set()
    for group in sorted(members, key=lambda i: min(levels[key] for key in members[i])):
        if upper[group] < lower[group]:
            continue
        if group == root:
            admitted.add(group)
            continue
        if group not in parent or parent[group] not in admitted:
            continue
        updates = {}
        ancestor, limit = parent[group], upper[group] - 2 * Q
        possible = True
        while heights[ancestor] > limit:
            if limit < lower[ancestor] or (pinned_sea and ancestor == root):
                possible = False
                break
            updates[ancestor] = limit
            if ancestor == root:
                break
            ancestor, limit = parent[ancestor], limit - 2 * Q
        if possible:
            heights.update(updates)
            admitted.add(group)
    valid = {key for key in masks if class_for[key] in admitted}
    stages = {key: heights[class_for[key]] for key in masks}
    refused = [
        {
            "reach": key,
            "band": levels[key],
            "stage_q": stages[key],
            "minimum_stage_for_80m_cut_and_8m_depth_q": minimum[key],
            "shared_stage_lower_q": lower[class_for[key]],
            "shared_stage_upper_q": upper[class_for[key]],
            "reason": "infeasible local/ancestor cut-depth bounds or no admitted descending outlet",
        }
        for key in masks
        if key not in valid
    ]
    if terminal not in valid:
        return None, "terminal_exceeds_80m_cut_or_depth_bounds"
    terrain, water = original.copy(), np.zeros_like(original)
    for key in valid:
        carve(original, masks[key], stages[key], terrain, water)
        if key in crests:
            if np.any(original[crests[key]] - stages[key] > 80 * Q):
                return None, "weir_cut_exceeds_80m"
            terrain[crests[key]] = stages[key]
    if wants_edge:
        crest_edge = edge_crest(masks[terminal], original, stages[terminal])
        if not crest_edge.any() or np.any(
            original[crest_edge] - stages[terminal] > 80 * Q
        ):
            return None, "terminal_edge_crest_missing_or_cut_exceeds_80m"
        terrain[crest_edge] = stages[terminal]
    source = keeper(masks[terminal], stages[terminal])
    source["split_reach_refusals"] = refused
    source["constructed_reaches"] = len(valid)
    return (terrain, water, [source]), None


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
    if wants_edge:
        crest = edge_crest(mask, original, stage)
        if not crest.any():
            return None, "no_cut_bounded_edge_crest"
    terrain[crest] = stage
    if np.any(water[mask] < 8 * Q) or np.any(original - terrain > 80 * Q):
        return None, "merged_reach_exceeds_80m_cut_or_8m_depth_bounds"
    return (terrain, water, [keeper(mask, stage)]), None


def sea_mask_for(summary, shape):
    mask = np.zeros(shape, dtype=bool)
    for start, stop in summary.get("sea_mask_runs", []):
        if not 0 <= start < stop <= mask.size:
            raise ValueError("Invalid captured sea-mask interval")
        mask.ravel()[start:stop] = True
    return mask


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
    sea_level = geometry.get("seaLevel")
    if sea_level is None:
        ocean[:] = False
    else:
        sea_level = round(float(sea_level) * Q) / Q
        # Preserve stock_water's existing 40m/192m tapered mapped-sea cut.
        inside = ndimage.distance_transform_edt(ocean) * SPACING
        desired = np.maximum(0, sea_level - 40 * np.clip(inside / 192, 0, 1))
        base[ocean] = np.minimum(base[ocean], np.rint(desired[ocean] * Q))
    dry_valley = lines & ~(river | lakes | ocean)
    base[dry_valley] = np.maximum(0, base[dry_valley] - int(3.5 * Q))
    supported = width_support((river | lakes) & ~ocean)
    supported[[0, -1], :] = False
    supported[:, [0, -1]] = False
    labels, count = ndimage.label(supported, FOUR)
    terrain, water = base.copy(), np.zeros_like(base)
    if ocean.any():
        water[ocean] = np.maximum(0, round(sea_level * Q) - base[ocean])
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
            reach_proposal(
                base,
                mask,
                lakes,
                wants_edge,
                ocean,
                None if sea_level is None else round(sea_level * Q),
            )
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
    options = {
        "sea_mask": ocean,
        "sea_level": sea_level,
        "original_heightmap": original / Q,
    }
    first = gate(terrain / Q, water / Q, sources, **options)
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
        if ocean.any():
            water[ocean] = np.maximum(0, round(sea_level * Q) - base[ocean])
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
    final, sources, dropped = drop_failed(terrain / Q, water / Q, sources, **options)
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
        "sea_level_m": sea_level or 0.0,
        "construction": "at-rest-v2",
        "sea_mask_runs": np.flatnonzero(np.diff(np.r_[False, ocean.ravel(), False]))
        .reshape(-1, 2)
        .tolist(),
        "surface_water_classification": classification,
        "at_rest_gate": final,
        "at_rest_candidates": records,
        "mapped_river_length": _river_length(geometry, water),
        "narrow_dry_valley_nodes": int(dry_valley.sum()),
        "unbounded_ocean_nodes_dropped": 0,
        "retained_sea_wet_nodes": int(((water > 0) & ocean).sum()),
        "width_excluded_mapped_nodes": int(((river | lakes) & ~supported).sum()),
        "water_max_cut_m": float((original - terrain)[~ocean].max() / Q),
        "sea_max_cut_m": float((original - terrain)[ocean].max() / Q)
        if ocean.any()
        else 0,
        "water_max_raise_m": 0,
        "starting_water": "No automatic reservoir; only final-gated reaches and lakes.",
    }


def drop_failed(ground, depth, sources, **options):
    """Rule6 closure: drop failing water, then recheck its possible upstreams."""
    water = np.asarray(depth).copy()
    sources = list(sources)
    dropped = []
    while True:
        checked = gate(ground, water, sources, **options)
        if checked["pass"]:
            checked["water"] = water
            return checked, sources, dropped
        sea = options.get("sea_mask", np.zeros_like(water, dtype=bool))
        current, _ = ndimage.label((water > 0) & ~sea, FOUR)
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
