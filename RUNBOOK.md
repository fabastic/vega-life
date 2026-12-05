# Run book: checking rounds 9–100 and mega round 2

Rounds 9–100 and mega round 2 were built on 2026-12-04 as code and tests only. No population check has run on anything after `6d024a8`; the few rates quoted since come from small diagnostic scripts on 60-300 lives.
This file says what to run, in what order, what each step should move, and which numbers are judgement rather than
data. Round details are in `docs/history/round9.md`, `docs/history/round12.md`, `docs/history/round14.md` and `docs/history/round21.md`.

## 1. The quick way (one night)

```
python tools/check_all.py --sweep 400
```

This runs the full tests, the 400-life population check and the 9.5 sweep, written to `runs/_checks/latest.md`. It
tells you where the code stands now, but not which round moved which rate.

## 2. The careful way (commit by commit)

To keep the main checkout untouched, run each commit in its own worktree:

```
git worktree add ../vl-check <commit>
cd ../vl-check
python tools/population.py 400
cd ../vega-life
git worktree remove ../vl-check
```

| Step | Commit | Rounds | Expect |
|---|---|---|---|
| 0 | `6d024a8` | 9.1–9.2 (measured) | 28 of 31 targets inside their range; cancer deaths 24.7% ("unsure"). |
| 1 | `34dbf49` | 9.3–9.6 | Cancer deaths back under 24%; the sex gap 4–7 years; six held-out rates. |
| 2 | `c6798c9` | 10 | Depression and allostatic load may rise: identity and group costs add load. |
| 3 | `4b8d77a` | 11 | Small shifts in depression from coping. |
| 4 | `450010d` | 12 | Life expectancy by society against its country: expect fails, since mortality was not yet by society. |
| 5 | `f37b56d` | 13–20, with the two fixes | Lagos and Nigeria-like societies should fall toward their countries; the suicide share near 1.6%. |
| 6 | `bc42e56` | 21–26 | Births per woman and deaths before 5 by society move toward their countries; the Russian sex gap widens. |
| 7 | `96388af` | 32–37 | Conscientiousness and agreeableness rise and neuroticism falls with age. Watch depression: neuroticism feeds it. |
| 8 | `HEAD` | everything | Then run `python tools/population.py 400 --blocks 5` for the spread between seed blocks. |

The next steps, beyond the population check:
- **Predict held-out lives:** `python tools/predict.py 400` gives an AUC for depression and break-ups.
- **The arena experiments,** from the arena page or `arena.py`:
  - `society_swap`
  - `family_acceptance`
  - `ace_dose`
  - `structural_costs_off`
  - `coping_practice`
  - `work_abroad`
- **Once a life has run past 18 on this code,** score his own answers and the dictionary:
  - `python tools/psyche_score.py runs/<name>`
  - `python tools/budget.py runs/<name>`
  - `python tools/compare_minds.py <a>/hidden_30.pt <b>/hidden_30.pt`
  - `python tools/blimp.py runs/<name> <blimp_folder> --max 200` (BLiMP's data is not in the repo; download it yourself
    and check its licence first)

## 3. Numbers that are judgement, not data

These are the first places to look when a rate fails:

| Where | Value | Why it is there |
|---|---|---|
| `illness._wear` cancer base | 0.26 (was 0.33) | Offsets the longer smoking from 9.2. Set by arithmetic. |
| `world.SEX_HR` | 1.13 | The sex gap left after named causes; from the Gompertz slope. |
| `mental.DEP_TRIGGERS["schemas"]` | 0.8 | Schemas feed depression (Bishop 2022 seen only in search results). |
| `identity.DISPOSITION`, `TRANS`, `BROTHER_OR` | 0.22, 0.03, 1.33 | Set so the most open generation lands near Gallup and Williams. Birth order not checked. |
| `groups.GROUPS` | costs 0–0.6 | The structural cost of each membership. |
| `society.SOCIETIES` levels | 0–1 | All except violence, which follows World Bank homicide rates. |
| `society.CUSTOMS` | rates | Arranged marriage, dowry, work abroad, kin duty, withdrawal. |
| `hardships.SUICIDE` risk weights | 6 (depression), 1.5 (alcohol), 2 (hopelessness, the `nihilism` state) | The base rate matches the US; the weights are judgement. |
| `psyche` rates | various | Schema learning, coping wear 0.0005, attachment cut-offs, maturation sizes (`MATURE`). |
| `world.LAYOFF`, `family.SPLIT_EARLY` | 0.004, 0.003 | Older calibration, now named for the sweep. |

## 4. Known failures to expect

- **Cannabis ever tried, held out:** 34% against Gallup's 50% of US adults. The sample covers all regions.
- **Life expectancy by society:** some societies will still miss. Mortality by society is a uniform multiplier plus child deaths, and the region effects in `world.py` overlap with it.
- **PTSD over a life is too common:** about 17.5% of 120 lives (seeds 200-319) against 6.8% in the US (Kessler et
  al. 2005). The triggers left are real traumas (assault, mugging, being flooded out, war) at conditional rates near
  the literature, so the excess is more likely in how often those traumas happen. `test_rates_match_surveys` allows
  up to 20% and passes at 18%.
- **Resilience reads about 90% "resilient":** mood in the model recovers fast. This is a finding about the model, not a target.

## 5. Resuming an existing life

A life saved before these rounds, such as `runs/vega-10`, gains every new part when resumed:
- society
- identity, which keeps the orientation older code drew
- groups
- psyche

From the resume point on, that life follows this code, so it is no longer the same life it would have been.


## 6. Rounds 51–100 (run book v2, round 98)

Run these after step 8, in the same worktree way:

| Step | Commit | Rounds | Expect |
|---|---|---|---|
| 9 | `0e64e57` | 51 | Suicide, alcohol misuse and diabetes by society move toward their countries; Russian men's suicide rises. |
| 10 | `b4783da` | 52–53 | Unemployment in South African townships rises sharply (capped at 2.5× the average); phones arrive later where few are online. |
| 11 | `d802165` | 56–61 | Later retirement where pensions are thin; living with family cuts `alone` and care homes in tight societies; younger generations less religious. |
| 12 | `467dde5` | 62–67 | Emigrants take on their new society; early marriage and child labour appear in poor, arranged-marriage societies. |
| 13 | `3dc323e` | 68–80 | Suppressed feelings add a little load; weight shifts with the country's income and with conscientiousness. |
| 14 | `HEAD` | 81–100 | Network, experiments and pages only; no change to simulated outcomes beyond step 13. |
| 15 | `HEAD` after mega round 2 | M2 | Fewer men abroad and far fewer withdrawals in Japan and Korea; caste slights only for lower-caste lives; rejected LGBTQ+ lives a little lonelier; attachment near 56/25/19. |
| 16 | `HEAD` | more on him | friends as an adult (loneliness, depression), hobbies (load, community), identity by generation, housing (wealth, money stress), a boss (burnout, quits); see `docs/history/round51.md` |

Then run the arena experiments, which report the spread between seed blocks per effect (round 96):
- `swap_1` … `swap_5`
- `cash_transfer`
- `mentor`
- `early_education`
- `therapy_access`

**More judgement values (rounds 51–80):**
- **Unemployment and care exponents:** the ratios are capped at 0.4–2.5 for unemployment and 0.3–2.5 for care, and care uses an exponent of 0.3.
- **Phone delay:** a year per refusal.
- **Pension and coresidence formulas:** `Society.pension`, `Society.coresidence`.
- **Crime and divorce slopes:** `Society.crime`, `Society.divorce`.
- **Faith:** 0.004 a year by generation.
- **Child labour and early marriage:** rates in `Society._customs`.
- **Warming:** 2% a year from 2000.
- **Remittances:** 0.0008 a month.
- **Emotion regulation and self-esteem:** the shapes in `psyche.py`.
- **Exercise and diet terms:** in `illness._weight`.

**Findings already visible on small runs (not tuned away):**
- **Friend circles are small:** under one close friend on average.
- **Self-esteem dips at 20 and peaks near 60,** as expected.
- **Wealth inequality looks lower than countries' income inequality** on the few lives run.
