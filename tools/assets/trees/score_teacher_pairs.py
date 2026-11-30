"""Audit teacher agreement on a frozen blind pack; never fit weights."""

import argparse
import hashlib
import json
from pathlib import Path
import re

TRAITS = ("shape", "gap", "colour", "total")


def parse_answers(text):
    answers = {}
    end = 0
    for match in re.finditer(r"([1-8])\s*([AB=])", text.upper()):
        if text[end : match.start()].strip(" \n\r\t,;") or int(match[1]) in answers:
            raise ValueError("Expected one A/B/= answer for each pair, 1 through 8")
        answers[int(match[1])] = match[2]
        end = match.end()
    if text[end:].strip(" \n\r\t,;") or set(answers) != set(range(1, 9)):
        raise ValueError("Expected all eight answers")
    return answers


def score_feedback(pairs, answers):
    if len({p["pair"] for p in pairs}) != len(pairs) or set(answers) != {
        p["pair"] for p in pairs
    }:
        raise ValueError("Answers and frozen pairs differ")
    agreements = dict.fromkeys(TRAITS, 0)
    decisive, rows, workshop = 0, [], []
    for pair in pairs:
        answer = answers[pair["pair"]]
        if answer not in ("A", "B", "="):
            raise ValueError("Unknown teacher response")
        deltas = {
            trait: pair["A"][f"{trait}_gameplay"] - pair["B"][f"{trait}_gameplay"]
            for trait in TRAITS
        }
        predictions = {
            k: "A" if value > 0 else "B" if value < 0 else "="
            for k, value in deltas.items()
        }
        if answer != "=":
            decisive += 1
            for trait in TRAITS:
                agreements[trait] += predictions[trait] == answer
        if pair["category"] == "workshop":
            workshop.append(
                {
                    "genus": pair["genus"],
                    "preference": "none" if answer == "=" else pair[answer]["kind"],
                }
            )
        rows.append(
            {
                "pair": pair["pair"],
                "category": pair["category"],
                "answer": answer,
                "delta_A_minus_B": deltas,
                "predictions": predictions,
            }
        )
    return {
        "decisive_pairs": decisive,
        "no_preference_pairs": len(pairs) - decisive,
        "agreements": agreements,
        "workshop": workshop,
        "pairs": rows,
        "weights_fitted": False,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("decoder", type=Path)
    p.add_argument("answers", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    decoder = json.loads(a.decoder.read_text())
    result = score_feedback(
        decoder["pairs"], parse_answers(a.answers.read_text().strip())
    )
    result.update(
        pack_id=decoder["pack_id"],
        decoder_sha256=hashlib.sha256(a.decoder.read_bytes()).hexdigest(),
        answers_sha256=hashlib.sha256(a.answers.read_bytes()).hexdigest(),
        note="Ties excluded from agreement denominator. Selected, non-independent pilot pairs; not an unbiased validation accuracy.",
    )
    with a.out.open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(
        json.dumps({k: result[k] for k in ("decisive_pairs", "agreements", "workshop")})
    )


if __name__ == "__main__":
    main()
