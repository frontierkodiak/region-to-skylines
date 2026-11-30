"""Measure audited crown masks, freeze genus targets, score 21 retained trees."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps
from pycocotools import mask as coco

from measured_fitness import DEFAULT_WEIGHTS, extract_traits, score_traits


def mask_for(record):
    r = record["input"]
    w, h = record["output"]["width"], record["output"]["height"]
    box = np.array(r["bbox_xyxy"], dtype=int)
    box[[0, 2]] = np.clip(box[[0, 2]], 0, w)
    box[[1, 3]] = np.clip(box[[1, 3]], 0, h)
    region = np.zeros((h, w), dtype=bool)
    region[box[1] : box[3], box[0] : box[2]] = True
    choices = record["output"]["masks"]
    if not choices:
        raise ValueError(f"No SAM mask: {r['key']}")

    def overlap(m):
        mask = coco.decode(m["rle"]).astype(bool)
        return (mask & region).sum() / max((mask | region).sum(), 1)

    selected = max(choices, key=overlap)
    return coco.decode(selected["rle"]).astype(bool) & region


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("native_masks", type=Path)
    p.add_argument("reference_masks", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--measure-only", action="store_true")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    features = []
    for directory, domain in ((a.reference_masks, "photo"), (a.native_masks, "native")):
        records = []
        for path in sorted(directory.glob("*.json")):
            rec = json.loads(path.read_text())
            if "input" not in rec:
                continue
            r = rec["input"]
            image_path = Path(r["path"])
            if hashlib.sha256(image_path.read_bytes()).hexdigest() != r["sha256"]:
                raise ValueError("Changed source image")
            im = ImageOps.exif_transpose(Image.open(image_path)).convert("RGB")
            crown = mask_for(rec)
            try:
                trait, foreground = extract_traits(np.asarray(im), crown, domain=domain)
            except ValueError as error:
                raise ValueError(f"{r['key']}: {error}") from error
            row = {
                **r,
                "traits": trait,
                "mask_receipt_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
            features.append(row)
            # Private QA overlay: red is extracted foreground, yellow is crown boundary.
            pixels = np.array(im)
            pixels[foreground] = (
                0.55 * pixels[foreground] + 0.45 * np.array([255, 30, 30])
            ).astype(np.uint8)
            overlay = Image.fromarray(pixels)
            draw = ImageDraw.Draw(overlay)
            draw.rectangle(r["bbox_xyxy"], outline="yellow", width=2)
            overlay.thumbnail((250, 250))
            records.append((r["key"], overlay))
        for b in range((len(records) + 19) // 20):
            subset = records[b * 20 : (b + 1) * 20]
            canvas = Image.new("RGB", (1250, 1120), "#eee")
            draw = ImageDraw.Draw(canvas)
            for i, (name, overlay) in enumerate(subset):
                x, y = i % 5 * 250, i // 5 * 280
                draw.text((x + 3, y + 4), name, fill="black")
                canvas.paste(overlay, (x, y + 25))
            canvas.save(a.out / f"qa-{domain}-{b}.jpg", quality=92)
    if a.measure_only:
        (a.out / "features-only.json").write_text(json.dumps(features, indent=2) + "\n")
        return
    references = [r for r in features if r["domain"] == "photo"]
    native = [r for r in features if r["domain"] == "native"]
    targets, counts = {}, {}
    for genus in ("Gleditsia", "Tilia", "Ulmus"):
        targets[genus], counts[genus] = {}, {}
        for trait in DEFAULT_WEIGHTS:
            selected = [
                r for r in references if r["genus"] == genus and r["roles"].get(trait)
            ]
            targets[genus][trait] = [r["traits"]["vectors"][trait] for r in selected]
            counts[genus][trait] = len(selected)
            if len(selected) < 2:
                raise ValueError(f"Insufficient qualified targets: {genus}/{trait}")
    for r in native:
        r["fitness"] = score_traits(r["traits"]["vectors"], targets[r["genus"]])
    trees = []
    for identity in sorted({r["id"] for r in native}):
        views = [r for r in native if r["id"] == identity]
        if len(views) != 2 or {r["view"] for r in views} != {"close", "gameplay"}:
            raise ValueError("Each tree needs the two retained views")
        out = {"id": identity, "genus": views[0]["genus"], "kind": views[0]["kind"]}
        for r in views:
            for key, value in r["fitness"]["subscores"].items():
                out[f"{key}_{r['view']}"] = value
            out[f"total_{r['view']}"] = r["fitness"]["total"]
        for key in ("shape", "gap", "colour", "total"):
            out[f"{key}_mean"] = (out[f"{key}_close"] + out[f"{key}_gameplay"]) / 2
        trees.append(out)
    if len(trees) != 21:
        raise ValueError("Expected exactly 18 candidates and three anchors")
    (a.out / "measurements.json").write_text(
        json.dumps(
            {
                "features": features,
                "targets": targets,
                "target_counts": counts,
                "trees": trees,
                "default_weights": DEFAULT_WEIGHTS,
            },
            indent=2,
        )
        + "\n"
    )
    with (a.out / "trait-scores.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(trees[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(trees)
    print(json.dumps({"trees": len(trees), "target_counts": counts}), flush=True)


if __name__ == "__main__":
    main()
