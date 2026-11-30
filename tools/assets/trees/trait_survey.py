"""Make private, byte-bound training-only whole-crown QA contact sheets."""

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cohort")
    p.add_argument("out", type=Path)
    a = p.parse_args()
    import duckdb
    from cabinet import layout

    a.out.mkdir(parents=True, exist_ok=False)
    c = duckdb.connect(config={"threads": 4, "memory_limit": "4GB"})
    member = layout.cohort_dir(a.cohort) / "members.parquet"
    sql = """SELECT c.photo_id,c.observer_id,c.license,c.genus,c.split,m.sha256 AS media_sha256
    FROM read_parquet(?) c JOIN read_parquet(?) m USING(photo_id)
    WHERE c.split='train' AND m.variant='large' AND m.sha256 IS NOT NULL
    QUALIFY row_number() OVER(PARTITION BY c.photo_id ORDER BY m.fetched_at DESC)=1"""
    result = c.execute(sql, [str(member), str(layout.fetch_ledger_dir() / "*.parquet")])
    keys = [d[0] for d in result.description]
    refs = [dict(zip(keys, row)) for row in result.fetchall()]
    for r in refs:
        path = layout.object_path(r["media_sha256"])
        assert hashlib.sha256(path.read_bytes()).hexdigest() == r["media_sha256"]
        r["path"] = str(path)
    (a.out / "references.json").write_text(json.dumps(refs, indent=2) + "\n")
    pages = []
    for genus in ("Gleditsia", "Tilia", "Ulmus"):
        group = sorted(
            [r for r in refs if r["genus"] == genus], key=lambda r: r["photo_id"]
        )
        for b in range((len(group) + 29) // 30):
            items = group[b * 30 : (b + 1) * 30]
            im = Image.new("RGB", (1500, 1800), "#eeeeee")
            d = ImageDraw.Draw(im)
            for i, r in enumerate(items):
                x, y = i % 5 * 300, i // 5 * 300
                pic = ImageOps.exif_transpose(Image.open(r["path"])).convert("RGB")
                pic.thumbnail((290, 268))
                im.paste(pic, (x + (300 - pic.width) // 2, y + 28))
                d.text((x + 5, y + 5), str(r["photo_id"]), fill="black")
            name = f"{genus}-{b:02d}.jpg"
            im.save(a.out / name, quality=93)
            pages.append(
                {
                    "file": name,
                    "genus": genus,
                    "photo_ids": [r["photo_id"] for r in items],
                }
            )
    (a.out / "pages.json").write_text(json.dumps(pages, indent=2) + "\n")
    print(json.dumps({"photos": len(refs), "pages": len(pages)}))


if __name__ == "__main__":
    main()
