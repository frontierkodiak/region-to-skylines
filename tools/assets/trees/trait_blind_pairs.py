"""Eight informative native-frame pairs, with a decoder outside the served item."""

import argparse
import hashlib
import itertools
import json
from pathlib import Path
import random
import secrets

from PIL import Image

COMMON = {"Gleditsia": "honey locust", "Tilia": "linden", "Ulmus": "elm"}


def choose_pairs(rows):
    """Predeclared alternative: leaf-colour-only, not a failed genus judge."""
    ours = [r for r in rows if r["kind"] == "ours"]
    used, selected = set(), []
    eligible = []
    for left, right in itertools.combinations(ours, 2):
        if left["genus"] != right["genus"]:
            continue
        total = left["total_gameplay"] - right["total_gameplay"]
        alternative = left["colour_gameplay"] - right["colour_gameplay"]
        pair = {
            "left": left,
            "right": right,
            "category": "disagreement",
            "total_delta": total,
            "alternative_delta": alternative,
        }
        if total * alternative < 0:
            eligible.append((min(abs(total), abs(alternative)), pair))
    genus_counts = {}
    for _, pair in sorted(eligible, key=lambda x: x[0], reverse=True):
        genus = pair["left"]["genus"]
        if genus_counts.get(genus, 0) >= 2:
            continue
        selected.append(pair)
        used.add(frozenset((pair["left"]["id"], pair["right"]["id"])))
        genus_counts[genus] = genus_counts.get(genus, 0) + 1
        if len(selected) == 4:
            break
    if len(selected) != 4:
        raise ValueError(
            "Not four genuine colour-only disagreements; do not invent them"
        )
    anchor_ids = {
        "Tilia": "2402946167.Bigleaf Linden_Data",
        "Ulmus": "2456536855.American Elm_Data",
    }
    for genus, identity in anchor_ids.items():
        candidate = max(
            [r for r in ours if r["genus"] == genus and "15" in r["id"]],
            key=lambda r: r["total_gameplay"],
        )
        anchor = next(r for r in rows if r["id"] == identity)
        selected.append({"left": candidate, "right": anchor, "category": "workshop"})
        used.add(frozenset((candidate["id"], anchor["id"])))
    close = []
    for left, right in itertools.combinations(ours, 2):
        key = frozenset((left["id"], right["id"]))
        if left["genus"] == right["genus"] and key not in used:
            close.append(
                (abs(left["total_gameplay"] - right["total_gameplay"]), left, right)
            )
    close_genera = set()
    for difference, left, right in sorted(close, key=lambda x: x[0]):
        if left["genus"] in close_genera:
            continue
        selected.append(
            {
                "left": left,
                "right": right,
                "category": "close_call",
                "total_difference": difference,
            }
        )
        close_genera.add(left["genus"])
        if len(selected) == 8:
            break
    if len(selected) != 8:
        raise ValueError("Incomplete pair selection")
    return selected


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("measurements", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("decoder", type=Path)
    a = p.parse_args()
    if a.decoder.resolve().is_relative_to(a.out.resolve()):
        p.error("Decoder must not be in the served page tree")
    if a.decoder.exists():
        p.error("Do not overwrite an answer key")
    data = json.loads(a.measurements.read_text())
    pairs = choose_pairs(data["trees"])
    seed = secrets.token_hex(32)
    rng = random.Random(seed)
    rng.shuffle(pairs)
    a.out.mkdir(parents=True, exist_ok=False)
    a.decoder.parent.mkdir(parents=True, exist_ok=True)
    cards, decoder = [], []
    for number, pair in enumerate(pairs, 1):
        left, right = pair["left"], pair["right"]
        if rng.choice((False, True)):
            left, right = right, left
        sources = []
        for letter, tree in zip(("a", "b"), (left, right)):
            feature = next(
                f
                for f in data["features"]
                if f["domain"] == "native"
                and f["id"] == tree["id"]
                and f["view"] == "gameplay"
            )
            source = Path(feature["source"])
            if (
                hashlib.sha256(source.read_bytes()).hexdigest()
                != feature["source_sha256"]
            ):
                raise ValueError("A retained blind-pair source changed")
            # Fixed native-scale window; translate the crop, never rescale a tree.
            box = feature["traits"]["crown_bbox_xyxy"]
            cx = feature["crop"][0] + (box[0] + box[2]) / 2
            top = feature["crop"][1] + box[1] - 20
            if box[2] - box[0] > 218 or box[3] - box[1] > 218:
                raise ValueError("Crown would be clipped by the blind-pair crop")
            crop = [round(cx - 110), round(top), round(cx + 110), round(top + 240)]
            im = Image.open(source).convert("RGB").crop(crop)
            name = f"p{number:02d}-{letter}.png"
            im.save(a.out / name)
            sources.append(
                {
                    "letter": letter.upper(),
                    "id": tree["id"],
                    "source_sha256": feature["source_sha256"],
                    "crop": crop,
                    "published_image_sha256": hashlib.sha256(
                        (a.out / name).read_bytes()
                    ).hexdigest(),
                }
            )
        decoder.append(
            {
                "pair": number,
                "category": pair["category"],
                "genus": left["genus"],
                "A": left,
                "B": right,
                "sources": sources,
                "alternative": "colour-only",
                "view": "gameplay",
                "camera_distance": 140,
            }
        )
        cards.append(
            f"""<section aria-labelledby="q{number}"><h2 id="q{number}">{number}. Which looks more like a real {COMMON[left["genus"]]} in a city?</h2><div class="pair">"""
            + "".join(
                f'''<button class="option" data-pair="{number}" data-answer="{letter.upper()}" aria-label="Pair {number}, {letter.upper()}" aria-pressed="false"><img src="p{number:02d}-{letter}.png" width="220" height="240" loading="lazy" decoding="async" alt="Tree {letter.upper()}"><span>{letter.upper()}</span></button>'''
                for letter in ("a", "b")
            )
            + "</div></section>"
        )
    pack_id = hashlib.sha256(
        json.dumps(
            [s["published_image_sha256"] for d in decoder for s in d["sources"]]
        ).encode()
    ).hexdigest()[:16]
    with a.decoder.open("x") as f:
        json.dump(
            {
                "seed": seed,
                "pack_id": pack_id,
                "measurement_sha256": hashlib.sha256(
                    a.measurements.read_bytes()
                ).hexdigest(),
                "pairs": decoder,
            },
            f,
            indent=2,
        )
    a.decoder.chmod(0o600)
    (a.out / "index.html").write_text(
        """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Eight tree pairs</title><link rel="stylesheet" href="app.css"><script src="app.js" defer></script></head><body><main><header><h1>Eight tree pairs</h1><p>Pick A or B for each pair. Reply in one comment, like <code>1A 2B 3A …</code>.</p></header>"""
        + "".join(cards)
        + """<footer><label for="reply">Your reply</label><textarea id="reply" readonly rows="2"></textarea><button id="copy" type="button" disabled>Copy answers</button><p id="status" aria-live="polite"></p></footer></main></body></html>"""
    )
    (a.out / "app.css").write_text(
        """*{box-sizing:border-box}body{margin:0;background:#f4f2eb;color:#20312b;font:17px/1.45 system-ui,-apple-system,sans-serif}main{max-width:760px;margin:auto;padding:24px 14px 48px}h1{font-size:32px;line-height:1.1;letter-spacing:-.04em;margin:0 0 12px}header{margin-bottom:28px}section{margin:0 0 30px;padding:18px 12px;background:#fff;border:1px solid #dddcd4;border-radius:12px}h2{font-size:18px;line-height:1.4;margin:0 0 14px;font-weight:550}.pair{display:grid;grid-template-columns:1fr 1fr;gap:10px}.option{appearance:none;padding:0;border:3px solid transparent;background:#f4f2eb;color:inherit;border-radius:7px;overflow:hidden;font:inherit;cursor:pointer;min-width:0}.option img{display:block;width:100%;height:auto}.option span{display:block;min-height:44px;padding:9px;font-weight:650}.option[aria-pressed=true]{border-color:#246b4e;background:#d9eadf}.option:focus-visible,button:focus-visible{outline:3px solid #ad633d;outline-offset:3px}footer{padding:14px 4px}footer label{font-weight:600}textarea{display:block;width:100%;resize:vertical;font:18px/1.5 ui-monospace,monospace;padding:12px;margin:8px 0 12px;background:white;border:1px solid #bbb;border-radius:6px}#copy{font:inherit;min-height:48px;width:100%;border:0;border-radius:6px;background:#246b4e;color:white;padding:12px}#copy:disabled{background:#8c9790}#status{min-height:24px;margin:8px 0}code{font-size:.95em}@media(min-width:600px){main{padding:40px 24px}section{padding:22px}.pair{gap:16px}h2{font-size:20px}}"""
    )
    (a.out / "app.js").write_text(
        """const key="eight-tree-pairs-PACK_ID";let picks={};try{picks=JSON.parse(localStorage.getItem(key)||"{}")}catch{}const options=[...document.querySelectorAll(".option")],reply=document.querySelector("#reply"),copy=document.querySelector("#copy"),status=document.querySelector("#status");function update(){options.forEach(b=>b.setAttribute("aria-pressed",String(picks[b.dataset.pair]===b.dataset.answer)));reply.value=Array.from({length:8},(_,i)=>`${i+1}${picks[i+1]||"?"}`).join(" ");copy.disabled=Object.keys(picks).filter(k=>picks[k]==="A"||picks[k]==="B").length!==8}options.forEach(b=>b.onclick=()=>{picks[b.dataset.pair]=b.dataset.answer;try{localStorage.setItem(key,JSON.stringify(picks))}catch{}status.textContent="";update()});copy.onclick=async()=>{try{await navigator.clipboard.writeText(reply.value);status.textContent="Copied"}catch{reply.focus();reply.select();status.textContent="Select and copy your reply above"}};update();"""
    )
    js_path = a.out / "app.js"
    js_path.write_text(js_path.read_text().replace("PACK_ID", pack_id))
    print(
        json.dumps(
            {
                "pairs": len(decoder),
                "categories": {
                    c: sum(d["category"] == c for d in decoder)
                    for c in ("disagreement", "workshop", "close_call")
                },
                "files": len(list(a.out.iterdir())),
            }
        )
    )


if __name__ == "__main__":
    main()
