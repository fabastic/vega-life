"""One table of every population target and where its number comes from (round 18.2, after round 6.4 and Eddy et al.
2012 on transparency): tuned or held out, the range, what is measured, and the source as cited.

    python tools/sources.py            # prints the table as Markdown
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import population as P  # noqa: E402


def table() -> str:
    lines = ["| Rate | Kind | Range | What is measured | Source |", "|---|---|---|---|---|"]
    for kind, group in (("tuned", P.TARGETS), ("held out", P.HELDOUT)):
        for k, (lo, hi, unit, src) in group.items():
            lines.append(f"| {k.replace('_', ' ')} | {kind} | {lo}–{hi} | {unit} | {src} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(table())
