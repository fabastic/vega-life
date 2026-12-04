"""Sensitivity sweep (round 6.5): move one calibrated constant at a time by ±20% and record which population rates
move. It shows which constants the model hangs on, and which targets pass only because of a single tuned number.

    python tools/sensitivity.py            # 120 lives per arm, every constant below, writes runs/_sensitivity/
    python tools/sensitivity.py 60         # fewer lives, faster, noisier
    python tools/sensitivity.py 400 trigger layoff separation    # only knobs whose names contain these words

Every arm lives the same seeds, so a difference between arms is the constant, not chance in who was born. Lives run
with no network, like the population check. Rates that move by less than their own bootstrap noise are not reported
as moved."""
from __future__ import annotations

import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import population as P  # noqa: E402

OUT = ROOT / "runs" / "_sensitivity"

# name: (module, attribute, index into a tuple or None, what it is)
KNOBS = {
    "depression base hazard": ("vegalife.mental", "EPISODIC", ("depression", 0), "monthly onset hazard"),
    "ACE weight on depression": ("vegalife.ace", "DEP_PER_ACE", None, "log-hazard per ACE"),
    "recession entry scar": ("vegalife.timeline", "SCAR", None, "pay lost starting work in a recession"),
    "job-loss scar": ("vegalife.timeline", "JOBLOSS", None, "pay lost after a long-held job"),
    "loneliness proneness": ("vegalife.traits", "PUSH", ("loneliness",), "felt loneliness per SD"),
    "optimism": ("vegalife.traits", "PUSH", ("optimism",), "depression log-hazard per SD"),
    # Round 9.4-9.5: the depression triggers, layoffs and separation.
    "trigger: allostatic load": ("vegalife.mental", "DEP_TRIGGERS", ("allostatic_load",), "depression log-hazard"),
    "trigger: grief": ("vegalife.mental", "DEP_TRIGGERS", ("grief",), "depression log-hazard"),
    "trigger: loneliness": ("vegalife.mental", "DEP_TRIGGERS", ("loneliness",), "depression log-hazard"),
    "trigger: neuroticism": ("vegalife.mental", "DEP_TRIGGERS", ("neuroticism",), "depression log-hazard per unit"),
    "trigger: unemployed": ("vegalife.mental", "DEP_TRIGGERS", ("unemployed",), "depression log-hazard"),
    "trigger: schemas": ("vegalife.mental", "DEP_TRIGGERS", ("schemas",), "depression log-hazard per unit of load"),
    # Round 55: the judgement constants of rounds 14-53.
    "suicide base": ("vegalife.hardships", "SUICIDE", None, "monthly suicide hazard before risk factors"),
    "coping wear": ("vegalife.psyche", "AVOID_WEAR", None, "allostatic load per avoidance"),
    "maturation: conscientiousness": ("vegalife.psyche", "MATURE", ("conscientiousness",), "rise from 20 to 60"),
    "maturation: neuroticism": ("vegalife.psyche", "MATURE", ("neuroticism",), "fall from 20 to 60"),
    "group cost: lower caste": ("vegalife.groups", "GROUPS", ("lower caste", 0), "structural cost"),
    "group cost: disabled": ("vegalife.groups", "GROUPS", ("disabled", 0), "structural cost"),
    "sex hazard ratio": ("vegalife.world", "SEX_HR", None, "men's hazard over women's"),
    "layoff rate": ("vegalife.world", "LAYOFF", None, "monthly chance of losing a job"),
    "separation, first 10 years": ("vegalife.family", "SPLIT_EARLY", None, "monthly chance a partner leaves"),
}


def _set(spec: tuple, factor: float) -> None:
    import importlib
    mod, attr, idx, _ = spec
    m = importlib.import_module(mod)
    v = getattr(m, attr)
    if idx is None:
        setattr(m, attr, v * factor)
    elif len(idx) == 1:                       # a dict entry
        v[idx[0]] = v[idx[0]] * factor
    else:                                     # a dict entry that is a tuple: scale one element
        key, i = idx
        t = list(v[key])
        t[i] = t[i] * factor
        v[key] = tuple(t)


def _arm(args):
    seed, spec, factor = args
    if spec is not None:
        _set(spec, factor)
    return P.one(seed, 105)


def run(n: int = 120, only: list = ()) -> dict:
    seeds = list(range(9000, 9000 + n))
    out = {"lives": n, "when": time.strftime("%Y-%m-%d %H:%M"), "knobs": {}}
    with mp.Pool(max(1, mp.cpu_count() - 2), maxtasksperchild=1) as pool:   # fresh worker per life: no leaked patch
        base_rows = pool.map(_arm, [(s, None, 1.0) for s in seeds])
        base = P.summarise(base_rows)
        noise = {x["name"]: (x["ci"][1] - x["ci"][0]) / 2 for x in base["lines"]}
        bval = {x["name"]: x["value"] for x in base["lines"]}
        for name, spec in KNOBS.items():
            if only and not any(w in name for w in only):
                continue
            moved = {}
            for factor in (0.8, 1.2):
                rows = pool.map(_arm, [(s, spec, factor) for s in seeds])
                for x in P.summarise(rows, boot=0)["lines"]:
                    d = x["value"] - bval[x["name"]]
                    if abs(d) > noise[x["name"]]:
                        moved.setdefault(x["name"], {})[str(factor)] = round(d, 3)
            out["knobs"][name] = {"what": spec[3], "moved": moved}
    return out


def markdown(rep: dict) -> str:
    lines = [f"# Sensitivity sweep: {rep['lives']} lives per arm ({rep['when']})", "",
             "Each constant moved to 80% and 120% of its value; a rate is listed when it moved by more than half its "
             "95% bootstrap interval.", ""]
    for name, k in rep["knobs"].items():
        lines.append(f"## {name} ({k['what']})")
        if not k["moved"]:
            lines += ["No rate moved beyond its noise.", ""]
            continue
        lines += ["| Rate | at 80% | at 120% |", "|---|---|---|"]
        for r, d in sorted(k["moved"].items()):
            lines.append(f"| {r.replace('_', ' ')} | {d.get('0.8', '')} | {d.get('1.2', '')} |")
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 120
    rep = run(n, [a for a in sys.argv[2:] if not a.isdigit()])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    (OUT / "report.md").write_text(markdown(rep), encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(markdown(rep))


if __name__ == "__main__":
    main()
