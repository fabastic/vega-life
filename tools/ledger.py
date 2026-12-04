"""Every value the code itself calls judgement or unchecked (round 55): file, line and the comment, so the numbers that
rest on no checked source can be found in one place, and kept in step with RUNBOOK.md section 3.

    python tools/ledger.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORDS = re.compile(r"judgement|not checked|unverified|not page-checked|seen in search results", re.I)


def ledger() -> list:
    rows = []
    for path in sorted((ROOT / "vegalife").glob("*.py")):
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if WORDS.search(line):
                rows.append((f"vegalife/{path.name}", i, line.strip()[:140]))
    return rows


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    rows = ledger()
    print(f"# Judgement ledger: {len(rows)} lines\n\n| File | Line | Text |\n|---|---|---|")
    for f, i, text in rows:
        print(f"| {f} | {i} | {text.replace('|', '/')} |")
