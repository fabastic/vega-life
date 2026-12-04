"""Score his own answers against the simulator's truth (round 45): what he said at 18, 30 and 50, from a run's
psyche_answers.jsonl (written by trainer._ask_psyche).

  story      redemption and contamination counted in his told story (psyche.story_score) against his record
  items      his 1-6 answers to the schema items against the simulator's schema strengths (Spearman-like rank r)
  repeat     how often he gives the same answer to the same item a measurement later (his ceiling, round 8.2)
  clarity    word overlap between his "who are you?" answers across ages (psyche.clarity_of)

    python tools/psyche_score.py runs/vega-10
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vegalife.psyche import ITEMS, clarity_of, story_score  # noqa: E402


def digit(answer: str) -> Optional[int]:
    m = re.search(r"[1-6]", answer or "")
    return int(m.group()) if m else None


def rank_r(xs: List[float], ys: List[float]) -> Optional[float]:
    if len(xs) < 3:
        return None
    rx = {v: i for i, v in enumerate(sorted(set(xs)))}
    ry = {v: i for i, v in enumerate(sorted(set(ys)))}
    a, b = [rx[x] for x in xs], [ry[y] for y in ys]
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    num = sum((p - ma) * (q - mb) for p, q in zip(a, b))
    den = (sum((p - ma) ** 2 for p in a) * sum((q - mb) ** 2 for q in b)) ** 0.5
    return round(num / den, 3) if den else None


def score(records: List[dict]) -> Dict[str, object]:
    first = [r for r in records if not r.get("repeat")]
    out: Dict[str, object] = {"ages": [r["age"] for r in first]}
    for r in first:
        told = story_score(r.get("story", ""))
        truth = r.get("truth", {})
        pairs = [(digit(a), truth.get("schemas", {}).get(k)) for k, items in ITEMS.items() for i, a in
                 r.get("items", {}).items() if i in items]
        pairs = [(a, t) for a, t in pairs if a is not None and t is not None]
        out[f"at {r['age']}"] = {"story": told, "record": truth.get("record"), "answered": len(pairs),
                                 "items_r": rank_r([a for a, _ in pairs], [t for _, t in pairs])}
    agree = []
    for rep in (r for r in records if r.get("repeat")):
        base = next((r for r in first if r["age"] == rep["age"]), None)
        if base:
            same = [digit(base["items"].get(i)) == digit(a) for i, a in rep["items"].items()
                    if digit(a) is not None and digit(base["items"].get(i)) is not None]
            if same:
                agree.append(sum(same) / len(same))
    out["repeat_agreement"] = round(sum(agree) / len(agree), 3) if agree else None
    out["clarity"] = round(clarity_of([r.get("who", "") for r in first]), 3)
    return out


def main() -> None:
    path = Path(sys.argv[1]) / "psyche_answers.jsonl"
    if not path.exists():
        print("No psyche_answers.jsonl yet: the life has not reached 18 since round 13.1.")
        return
    records = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(score(records), indent=1))


if __name__ == "__main__":
    main()
