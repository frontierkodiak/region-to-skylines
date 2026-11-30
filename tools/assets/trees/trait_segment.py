"""Geometry-prompted crown masks from the existing served SAM application."""

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import urllib.request

MODEL_ID = "8101f02a7bb2b08bd6fe3fcb7875b275feebf96fcf209e0b01a38909ea3c61a4"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    rows = json.loads(a.manifest.read_text())
    with urllib.request.urlopen(
        "http://127.0.0.1:9120/v1/segment", timeout=30
    ) as response:
        health = json.load(response)
    if health["model_id"] != MODEL_ID or not health["ready"]:
        raise ValueError("Unexpected segmentation service identity")
    (a.out / "service.json").write_text(json.dumps(health, indent=2) + "\n")

    def one(r):
        target = a.out / (r["key"] + ".json")
        source = Path(r["path"])
        payload = source.read_bytes()
        digest = hashlib.sha256(payload).hexdigest()
        if digest != r["sha256"]:
            raise ValueError("Changed mask input")
        if target.exists():
            old = json.loads(target.read_text())
            if old["input"] != r:
                raise ValueError("Refusing changed mask request under cached identity")
            return r["key"]
        body = {
            "media_base64": base64.b64encode(payload).decode(),
            "media_sha256": digest,
            "boxes": [r["bbox_xyxy"]],
            "box_labels": [True],
            "expected_model_id": MODEL_ID,
        }
        request = urllib.request.Request(
            "http://127.0.0.1:9120/v1/segment",
            data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=180) as response:
            output = json.load(response)
        if output.get("status") != "ok" or output.get("model_id") != MODEL_ID:
            raise ValueError(f"Segmentation failed: {r['key']}")
        target.write_text(json.dumps({"input": r, "output": output}, indent=2) + "\n")
        print(r["key"], len(output.get("masks", [])), flush=True)
        return r["key"]

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(one, rows))


if __name__ == "__main__":
    main()
