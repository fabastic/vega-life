"""BLiMP for a raised life (round 7.1): does his network prefer the grammatical sentence of each minimal pair?

BLiMP (Warstadt et al. 2020) is 67 sets of 1,000 minimal pairs, one grammatical and one not, differing in one place.
A model passes a pair when it gives the grammatical sentence the higher total log-probability. His model reads bytes,
so a sentence's score is the sum of its bytes' log-probabilities after BOS. Results are reported by phenomenon.

The data is not included. BLiMP is published by its authors (github.com/alexwarstadt/blimp; check its licence before
use). Put its .jsonl files in one folder, then:

    python tools/blimp.py runs/<name> path/to/blimp_folder           # his latest checkpoint
    python tools/blimp.py runs/<name> path/to/blimp_folder --max 200  # 200 pairs per file, faster

Each line needs "sentence_good" and "sentence_bad"; "linguistics_term" (or the file name) groups the results.
Reading and scoring only: nothing is trained.
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vegalife.model import BOS, VOCAB, encode  # noqa: E402


@torch.no_grad()
def logprob(model, sentences: List[str], device) -> List[float]:
    """Total log-probability of each sentence's bytes, given BOS, under the model (truncated to its context)."""
    ctx = model.shape.ctx
    out = []
    for s in sentences:
        ids = [BOS] + encode(s)[: ctx - 1]
        x = torch.tensor([ids], device=device)
        logits = model(x)[0, :-1, :VOCAB].float()
        lp = F.log_softmax(logits, -1).gather(1, x[0, 1:, None]).squeeze(1)
        out.append(float(lp.sum()))
    return out


def score_pairs(model, pairs: Iterable[Tuple[str, str, str]], device) -> Dict[str, dict]:
    """pairs: (group, good, bad). Returns {group: {"right", "of", "accuracy"}} and an "all" row."""
    tally = defaultdict(lambda: [0, 0])
    for group, good, bad in pairs:
        g, b = logprob(model, [good, bad], device)
        tally[group][0] += g > b
        tally[group][1] += 1
        tally["all"][0] += g > b
        tally["all"][1] += 1
    return {k: {"right": r, "of": n, "accuracy": round(r / n, 4)} for k, (r, n) in tally.items()}


def read_pairs(folder: Path, limit: int = 0) -> List[Tuple[str, str, str]]:
    pairs = []
    for f in sorted(folder.glob("*.jsonl")):
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines()):
            if limit and i >= limit:
                break
            if not line.strip():
                continue
            d = json.loads(line)
            pairs.append((d.get("linguistics_term") or f.stem, d["sentence_good"], d["sentence_bad"]))
    return pairs


def main() -> None:
    from vegalife.chat import _load
    run, folder = Path(sys.argv[1]), Path(sys.argv[2])
    limit = int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 0
    device = torch.device("cpu")
    model, name, _, _, age, source = _load(run, device)
    res = score_pairs(model.float() if next(model.parameters()).dtype != torch.float32 else model,
                      read_pairs(folder, limit), device)
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"# BLiMP for {name} ({source}, age {age / 12:.1f})\n\n| Phenomenon | Accuracy | Pairs |\n|---|---|---|")
    for k, v in sorted(res.items(), key=lambda kv: (kv[0] != "all", kv[0])):
        print(f"| {k} | {v['accuracy']:.1%} | {v['of']} |")


if __name__ == "__main__":
    main()
