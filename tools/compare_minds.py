"""Compare two minds (round 42, round 3 B3): after a what-if, which dictionary features one network uses and the
other does not. Fits one feature dictionary to both sets of hidden states together, then ranks features by the
difference in how often they fire, as Cohen's d over the pooled spread.

    python tools/compare_minds.py runs/A/hidden_30.pt runs/B/hidden_30.pt     # reads two saved state sets

The two runs must have the same width (the same model shape at that age). Reading is all it does.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import List

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vegalife.features import train  # noqa: E402


def compare(a: torch.Tensor, b: torch.Tensor, n: int = 0, top: int = 10, steps: int = 1500) -> List[dict]:
    if a.shape[1] != b.shape[1]:
        raise ValueError(f"widths differ: {a.shape[1]} and {b.shape[1]}")
    X = torch.cat([a, b]).float()
    sae = train(X, n or min(4 * X.shape[1], 2048), l1=1e-3, steps=steps)
    with torch.no_grad():
        fa, fb = sae.encode(a.float()), sae.encode(b.float())
    sd = torch.cat([fa, fb]).std(0).clamp_min(1e-8)
    d = (fa.mean(0) - fb.mean(0)) / sd
    idx = torch.argsort(d.abs(), descending=True)[:top]
    return [{"feature": int(i), "d": round(float(d[i]), 3), "more_in": "first" if d[i] > 0 else "second"} for i in idx]


def main() -> None:
    a, b = torch.load(sys.argv[1]), torch.load(sys.argv[2])
    sys.stdout.reconfigure(encoding="utf-8")
    print("| Feature | d | Used more by |\n|---|---|---|")
    for r in compare(a, b):
        print(f"| {r['feature']} | {r['d']} | the {r['more_in']} |")


if __name__ == "__main__":
    main()
