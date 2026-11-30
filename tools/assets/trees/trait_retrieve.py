"""CPU framing retrieval over cached train photos, never a fitness/quality judge."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=False)
    rows = json.loads(a.manifest.read_text())

    def one(r):
        try:
            with Image.open(r["path"]) as raw:
                raw.draft("RGB", (256, 256))
                im = ImageOps.exif_transpose(raw).convert("RGB").resize((128, 128))
            x = np.asarray(im, dtype=float) / 255
            sky = (
                (x[..., 2] >= 0.95 * x[..., 0])
                & (x[..., 2] >= 0.9 * x[..., 1])
                & (x.mean(-1) > 0.5)
            )
            green = (x[..., 1] > 0.9 * x[..., 0]) & (x[..., 1] > 1.12 * x[..., 2])
            top = sky[:20].mean()
            sides = (sky[:96, :20].mean() + sky[:96, -20:].mean()) / 2
            ground = (~sky[-24:]).mean()
            centre = min(green[24:104, 24:104].mean() / 0.35, 1)
            score = float(top * sides * ground * centre)
            return {**r, "framing_score": score}
        except OSError:
            return {**r, "framing_score": -1, "decode_failed": True}

    with ThreadPoolExecutor(max_workers=4) as pool:
        ranked = list(pool.map(one, rows))
    ranked.sort(key=lambda r: r["framing_score"], reverse=True)
    (a.out / "ranking.json").write_text(json.dumps(ranked, indent=2) + "\n")
    for batch in range(4):
        group = ranked[batch * 30 : (batch + 1) * 30]
        canvas = Image.new("RGB", (1500, 1800), "#eee")
        draw = ImageDraw.Draw(canvas)
        for i, r in enumerate(group):
            with Image.open(r["path"]) as raw:
                raw.draft("RGB", (400, 400))
                im = ImageOps.exif_transpose(raw).convert("RGB")
                im.thumbnail((290, 265))
            x, y = i % 5 * 300, i // 5 * 300
            canvas.paste(im, (x + (300 - im.width) // 2, y + 28))
            draw.text((x + 5, y + 5), str(r["photo_id"]), fill="black")
        canvas.save(a.out / f"retrieved-{batch:02d}.jpg", quality=93)
    (a.out / "pages.json").write_text(
        json.dumps(
            [
                {
                    "file": f"retrieved-{b:02d}.jpg",
                    "genus": "Gleditsia",
                    "photo_ids": [r["photo_id"] for r in ranked[b * 30 : (b + 1) * 30]],
                }
                for b in range(4)
            ],
            indent=2,
        )
        + "\n"
    )
    print(
        json.dumps(
            {
                "ranked": len(ranked),
                "decode_failures": sum(r.get("decode_failed", False) for r in ranked),
                "manifest_sha256": hashlib.sha256(a.manifest.read_bytes()).hexdigest(),
            }
        )
    )


if __name__ == "__main__":
    main()
