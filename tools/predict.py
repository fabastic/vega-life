"""Predicting held-out lives (round 18.3, after round 8.4 and FAM's per-person accuracy): fit a logistic model on half
the lives, from what was fixed by 18 (his birth factors and his ACE score), and predict in the other half whether he
was ever depressed and whether a partnership ended. Reported as AUC: 0.5 is chance, 1 is perfect.

    python tools/predict.py 400        # lives from tools/population.py, run in parallel; nothing is written to runs/

A high AUC means the simulator's outcomes follow from its inputs, as they should; it is not evidence that they
follow from them as they do in real people. That comparison needs real cohort data.
"""
from __future__ import annotations

import multiprocessing as mp
import sys
from pathlib import Path
from typing import List, Tuple

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import population as P  # noqa: E402
from vegalife import factors as fx  # noqa: E402

OUTCOMES = {"ever depressed": "depressed", "partnership ended": "ex"}


def features(seed: int, row: dict) -> List[float]:
    F = fx.sample(seed)
    return [float(F[k]) for k in sorted(fx.ALL)] + [float(row["ace"] or 0)]


def fit(X: np.ndarray, y: np.ndarray, l2: float = 1.0, steps: int = 2000, lr: float = 0.1) -> Tuple[np.ndarray, float]:
    """Logistic regression by gradient descent on standardised inputs, with a ridge penalty."""
    w, b = np.zeros(X.shape[1]), 0.0
    for _ in range(steps):
        p = 1 / (1 + np.exp(-(X @ w + b)))
        g = p - y
        w -= lr * (X.T @ g / len(y) + l2 * w / len(y))
        b -= lr * g.mean()
    return w, b


def auc(score: np.ndarray, y: np.ndarray) -> float:
    """The chance a random positive scores above a random negative (ties count half)."""
    pos, neg = score[y == 1], score[y == 0]
    if not len(pos) or not len(neg):
        return float("nan")
    return float(((pos[:, None] > neg[None, :]).sum() + 0.5 * (pos[:, None] == neg[None, :]).sum()) / (len(pos) * len(neg)))


def evaluate(X: np.ndarray, ys: dict) -> dict:
    half = len(X) // 2
    mu, sd = X[:half].mean(0), X[:half].std(0) + 1e-9
    Z = (X - mu) / sd
    out = {}
    for name, y in ys.items():
        w, b = fit(Z[:half], y[:half])
        out[name] = {"auc": round(auc(Z[half:] @ w + b, y[half:]), 3), "base_rate": round(float(y.mean()), 3)}
    return out


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 400
    seeds = list(range(9000, 9000 + n))
    with mp.Pool(max(1, mp.cpu_count() - 2)) as pool:
        rows = pool.starmap(P.one, [(s, 105) for s in seeds])
    keep = [(s, r) for s, r in zip(seeds, rows) if r["years"] >= 30]
    X = np.array([features(s, r) for s, r in keep])
    ys = {name: np.array([float(bool(r[key])) for _, r in keep]) for name, key in OUTCOMES.items()}
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"# Predicting held-out lives: {len(keep)} lives reaching 30, half to fit, half to test\n")
    print("| Outcome | AUC | Base rate |\n|---|---|---|")
    for name, v in evaluate(X, ys).items():
        print(f"| {name} | {v['auc']} | {v['base_rate']} |")


if __name__ == "__main__":
    main()
