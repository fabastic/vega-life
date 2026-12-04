# Validation report

Organised as ISPOR-SMDM recommend (Eddy et al. 2012, *Medical Decision Making* 32(5):733-743): face, internal, cross,
external and predictive validity, with sensitivity reported apart. Only the abstract of that paper was read. It applies
to the exact version reported, so each result below names the commit it was measured on. **Everything after `6d024a8`
is built but not run**, and the gaps are stated.

## Face validity

- **Experts:** no outside expert has reviewed the model.
- **Own review:**
  - every rule names its source, or says it is judgement (`tools/ledger.py` lists them, 59 lines on 2026-12-04)
  - the round logs record why each rule was added
  - a read-only audit before publishing checked hygiene, sensitive content, licences, standards and claims (`PUBLISHING.md`)
- **To do:** review by a demographer or epidemiologist and by someone with lived knowledge of the societies modelled, before any claim about them.

## Internal validity (verification)

- **Tests:** about 280 tests cover the modules, their wiring and the tools:
  - the cross-module wiring tests (`tests/test_wiring.py`)
  - the consistency tests (`tests/test_consistency.py`)
  - the lifetime-rate tests on the customs (`tests/test_society.py`)
- **Last full-suite results:**
  - on `26f79ba`: 278 passed and 1 failed. That test was fixed in `f959b36`.
  - on `e5369a9` and the commits during the run: 286 passed, 0 failed (2026-12-04). Commits after `1dff4f2` have not had a full run.
- **Reproducibility:** seeds reproduce lives. A resumed life equals an uninterrupted one (`tests/test_resume.py`).
- **Small diagnostics run during development** (scripts, not the population check):
  - adult smoking 11.2% on 300 lives
  - attachment 53/23/22 on 60 lives
  - identity by generation on about 260 North American lives per cohort
  - lifetime rates implied by each custom (analytic)

## Cross validity

None yet. Candidates are other life-course microsimulations, such as the Future Adult Model (Tysinger 2020) and
Statistics Canada's models (OpenM++), on the rates they share.

## External validity

These are the held-out targets, never used to set a rule:

| Target | Last measured | Result |
|---|---|---|
| Lifetime anxiety disorder (31.1%, NIMH) | `6d024a8`, 400 lives | 35.4%, inside 22–40% |
| Living alone at 65+ (26%, Pew 2025) | `6d024a8`, 400 lives | 21%, inside 18–34% |
| Ever tried cannabis (50%, Gallup 2023) | `6d024a8`, 400 lives | 34%, **fails** (range 38–62%); the sample covers all regions, the figure is the US |
| Tinnitus, adults (about 10%, NIDCD) | not run | — |
| Macular degeneration, 40+ (12.6%, Rein 2022) | not run | — |
| Tooth decay by 64 (89.9%, NIDCR) | not run | — |
| Wealth Gini vs income Gini, across societies | not run | — |
| Money strain vs poverty, across societies | not run | — |

The 38 tuned targets are calibration, not external validation. The last full report (`6d024a8`, 400 lives) had 28 of
31 inside their range, with depression screening and stroke deaths "unsure".

## Predictive validity

None. No prospective comparison has been made. Round 18.3's `tools/predict.py` measures how well a life's start
predicts its outcomes inside the simulator (AUC). That tests internal coherence, not prediction of real lives.

## Sensitivity

- **Last sweep:** 100 lives per arm, before round 9. No tested constant moved a target beyond its noise at ±20%.
- **Current sweep** (`tools/sensitivity.py`) now also covers the depression triggers, layoffs, separation, the suicide base, coping wear, maturation, group costs and the sex hazard ratio. It is meant to run at 400 lives overnight (`python tools/check_all.py --sweep 400`).

## What must run before results are published

These come from `RUNBOOK.md`:
1. The population check at each step of the run order, from `6d024a8` to the current commit.
2. The sweep at 400 lives.
3. The held-out rates and cross-society correlations above.
4. `--blocks 5` for the spread between seed blocks.
5. The arena experiments, with their block spreads.
