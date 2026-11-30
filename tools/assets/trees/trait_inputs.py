"""Resolve the frozen training photo pilot and retained native scoring inputs."""

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidates", type=Path)
    p.add_argument("anchors", type=Path)
    p.add_argument("references", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    from cabinet import layout

    a.out.mkdir(parents=True, exist_ok=False)
    records = []
    pairs = json.loads((a.candidates / "fresh-city/specimens.json").read_text())
    for pair in pairs:
        stem = pair["specimens"][0]["name"].split(".")[0]
        genus = next(g for g in ("Gleditsia", "Tilia", "Ulmus") if g in stem)
        for view in ("close", "gameplay"):
            path = a.candidates / "fresh-city/session/shots" / f"{stem}-{view}.png"
            box = (200, 160, 960, 1060) if view == "close" else (650, 350, 960, 780)
            records.append(
                {
                    "id": stem,
                    "genus": genus,
                    "kind": "ours",
                    "view": view,
                    "source": str(path),
                    "source_sha256": sha(path),
                    "crop": box,
                }
            )
    anchor_frames = json.loads((a.anchors / "frames.json").read_text())
    for f in anchor_frames:
        if not f["anchor"] or f["view"] == "billboard":
            continue
        path = a.anchors / f["file"]
        assert sha(path) == f["sha256"]
        box = (600, 120, 1320, 900) if f["view"] == "close" else (780, 300, 1140, 780)
        records.append(
            {
                "id": f["name"],
                "genus": f["genus"],
                "kind": "workshop",
                "view": f["view"],
                "source": str(path),
                "source_sha256": sha(path),
                "crop": box,
            }
        )
    for i, record in enumerate(records):
        image = Image.open(record["source"]).convert("RGB").crop(record["crop"])
        name = f"native-{i:02d}.png"
        image.save(a.out / name)
        record.update(path=str(a.out / name), sha256=sha(a.out / name))
    refs = json.loads(a.references.read_text())
    assert len(refs) == 84 and all(r["split"] == "train" for r in refs)
    for r in refs:
        r["path"] = str(layout.object_path(r["media_sha256"]))
        assert sha(Path(r["path"])) == r["media_sha256"]
    (a.out / "native.json").write_text(json.dumps(records, indent=2) + "\n")
    (a.out / "references.json").write_text(json.dumps(refs, indent=2) + "\n")
    for genus in ("Gleditsia", "Tilia", "Ulmus"):
        group = [r for r in refs if r["genus"] == genus]
        canvas = Image.new("RGB", (1250, 1800), "#eeeeee")
        draw = ImageDraw.Draw(canvas)
        for i, r in enumerate(group):
            x, y = (i % 5) * 250, (i // 5) * 300
            im = ImageOps.exif_transpose(Image.open(r["path"])).convert("RGB")
            im.thumbnail((240, 265))
            canvas.paste(im, (x + (250 - im.width) // 2, y + 25))
            draw.text((x + 5, y + 5), str(r["photo_id"]), fill="black")
        canvas.save(a.out / f"survey-{genus}.jpg", quality=93)
    print(json.dumps({"native_frames": len(records), "reference_photos": len(refs)}))


if __name__ == "__main__":
    main()
