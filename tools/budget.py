"""The data budget (round 44, round 7.5): at each age, how many bytes he has heard per parameter, against the rule of
thumb of about 20 training tokens per parameter for a compute-optimal model (Hoffmann et al. 2022; his model reads
bytes, so a byte stands in for a token, which flatters him). Reads a run's status.json; changes nothing.

    python tools/budget.py runs/vega-10
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import List

CHINCHILLA = 20


def table(status: dict) -> List[dict]:
    curves = status.get("curves", {})
    params = {round(a, 0): n for a, n in curves.get("params", [])}
    heard = {round(a, 0): n for a, n in curves.get("bytes_heard", [])}
    rows = []
    for age in sorted(set(params) & set(heard)):
        per = heard[age] / max(1, params[age])
        rows.append({"age": int(age), "params": params[age], "bytes": heard[age], "per_param": round(per, 3),
                     "of_rule": round(per / CHINCHILLA, 4)})
    return rows


def main() -> None:
    status = json.loads((Path(sys.argv[1]) / "status.json").read_text(encoding="utf-8"))
    rows = table(status)
    sys.stdout.reconfigure(encoding="utf-8")
    if not rows:
        print("This run's status has no bytes_heard curve: it was started before round 44.")
        return
    print("| Age | Parameters | Bytes heard | Per parameter | Share of 20 per parameter |\n|---|---|---|---|---|")
    for r in rows:
        print(f"| {r['age']} | {r['params']:,} | {r['bytes']:,} | {r['per_param']} | {r['of_rule']:.2%} |")


if __name__ == "__main__":
    main()
