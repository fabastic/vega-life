# Rounds 9–11: what validation found, and what comes after

Written 2026-12-04, after round 6's first pieces were built and run. Rounds 6–8 (`round6.md`) stay the plan for
validation, standard model tests and ablations; the rounds below act on what those tools have already shown, then
carry the life simulation into round 4's society work and the psychology phase.

## What round 6 showed

**Built and run:**
- Held-out targets (6.2): three published rates the simulator was never tuned to, reported apart (`tools/population.py`, `HELDOUT`).
- 95% bootstrap intervals on every rate (6.1).
- Sex-split targets for affairs and life expectancy (6.3): both sexes pass, but the gap between them is too small (see 9.6).
- A sensitivity sweep (6.5, `tools/sensitivity.py`).

**Held out, 400 lives (2026-12-04):**

| Rate | Simulated | Real | Verdict |
|---|---|---|---|
| Lifetime anxiety disorder | 35.3% | 31.1% (NIMH, NCS-R) | passes |
| Current adult smoking | 6.5% | 11.6% (CDC NHIS 2022) | too low |
| University degree by 30, North America | 2.8% | 37.7% of adults 25+ hold a bachelor's (Census 2022) | far too low |

The degree gap is a real model gap, not a measuring error: of 80 North American lives checked, 9 started university at 19 and 7 of those dropped out. Most get the vocational path.

**Sensitivity, 100 lives per arm:**
- No tested constant moved any target beyond its noise when set to 80% or 120%. The constants tested: depression base hazard, ACE weight, the recession scar, the job-loss scar, loneliness proneness, optimism.
- Even tripling the depression base hazard took 30 lives from 10 to 12 ever depressed. Depression onset is driven by events and triggers, not by that base rate.
- So retuning the base rate, as on 2026-11-25, barely moves the outcome: the shift from 30% to 33.75% that seemed to follow it was mostly noise.

---

## Round 9: fix what held-out validation caught

Each fix gets a new held-out target in exchange for the one it consumes, so the held-out set stays untouched by tuning.

**9.1 done (2026-12-04).** Three causes, found by following 400 North American lives to 30:
- The course he wanted was the best average interest over its subjects, and two-subject courses (trades, art,
  medicine) won far more often than chance because a short average swings further. Fits are now scaled by the square
  root of the subject count, and the trade no longer counts liking sport.
- Cost was checked against his own savings at 19, not his family's means, behind a hard cut-off. It now uses family
  status, and refusal grows with the shortfall instead.
- No route from two-year college to a bachelor's. Added for North America (CCRC Tracking Transfer).

| Measure, North American lives | Simulated | Real |
|---|---|---|
| Start a four-year degree at 19 | 37% | 45% of high school completers (NCES, 2022) |
| Of those, drop out | 30% | 36% (64% finish in six years, NCES, fall 2014 cohort) |
| College starters who transfer | 31% | about 33% (CCRC) |
| Transfers who finish | 46% | 48% (CCRC) |
| Degree by 30 | 30% (397 lives) | 37.7% of adults 25+ (Census 2022); range 28–46% |

"Degree by 30" is now a tuned target. Its held-out place goes to living alone at 65+ (Pew 2025: 26%): 19.5% on 400
lives, inside the range.

**9.2 done (2026-12-04).** Following 400 lives showed the cause: 98% of smokers quit for good, mostly in their 20s,
and none ever relapsed. Almost no one over 60 smoked. Uptake was also spread evenly from 12 to 25, so only half
started before 18. Three changes in `vegalife/hardships.py`:
- Uptake is concentrated before 18, with the same lifetime share (about a third ever smoke).
- Quit attempts and successful quits follow the published yearly rates by age (`TRIES`, `QUIT`), scaled by
  conscientiousness and having children.
- Ex-smokers can relapse, most often in the first years (`RELAPSE`). Quitting vaping no longer ends smoking too.

| Measure, 400 lives | Before | After | Real |
|---|---|---|---|
| Current smoking, adult years | 6.5% | 12.5% | 11.6% of US adults (CDC NHIS 2022, MMWR 73(29)) |
| Smokers who started before 18 | 50% | 87% | nearly 9 in 10 daily smokers (CDC, Youth and Tobacco Use) |
| Smoking at 60–69 | 0.4% | 14% | 45–64 is the highest US age group (CDC) |
| Quits per year, smokers 25–44 | about 6% (old fixed rule, estimated) | 12.4% | 12.4% (MMWR 73(29), Table 1) |
| Relapse after 1 year off | none | 14%, 10%, then 4% a year | 14% and 10% in years 2 and 3, under 5% after (Hughes, Peters & Naud 2008, from NHANES) |

The first months after quitting use the 14% band; no source was checked for that window. "Current smoking" is now a
tuned target. Its held-out place goes to ever having tried cannabis, chosen before it was measured: 34% of lives
reaching 40 against Gallup's 50% of US adults (July 2023). **It fails.** Part of the gap may be the mixed-region
sample against a US figure (6.4); that is not checked.

Side effect: cancer deaths rose from 21% to 24.7% of deaths (target 17–24%, now "unsure"). Smoking now lasts, and the
cancer weight in `illness.py` was set when it did not.

**Built, not run (2026-12-04).** These changes are committed but no population check has run on them yet; see "Run
next" at the end.
- **Cancer deaths.** The base cancer weight among causes of death went from 0.33 to 0.26, to offset the longer smoking
  (`illness.py`, `f6e7548`). It was set by arithmetic, not measured.
- **9.3: three new held-out rates** (`4297a7e`), each checked on its source page and chosen before it was measured:
  tinnitus in adults (NIDCD: roughly 10% in the past year), macular degeneration at 40+ (Rein et al. 2022: 11.6%
  early plus 0.9% late), and tooth decay by 64 (NIDCR: 89.9% of adults 20-64). With cannabis, anxiety and living
  alone, the held-out set has six rates.
- **9.4: depression triggers named** (`f0f379e`). The weights in the onset hazard are now `mental.DEP_TRIGGERS`.
  Behaviour is unchanged.
- **9.5: the sweep at scale is ready** (`9e56ef9`, `d430006`, `2772ff1`). It covers the layoff rate
  (`world.LAYOFF`), the early separation hazard (`family.SPLIT_EARLY`) and five triggers.
  `sensitivity.py` takes knob names, and `check_all.py --sweep 400` runs them after the population check.
- **9.6: the sex gap** (`90e60bf`, `34dbf49`). Men's all-cause hazard is now 1.15x and women's 1/1.15 (lowered to 1.13 in round 16, when suicide took part of the gap)
  (`world.SEX_HR`), from the Gompertz slope: 3.3 more years needs about exp(3.3 x 0.085) = 1.32 between the sexes.
  NCHS Data Brief 492 gives the 5.4-year gap, and men's age-adjusted death rates 1.40-1.55x women's within each race
  group. The gap is now a tuned target (4-7 years). Which causes carry the male excess is still open: the brief does
  not split causes by sex.

| # | Item | What done looks like | Source to check |
|---|---|---|---|
| 9.1 ★ | The path into university | Who applies, who gets in and who finishes, by family income and results: about 60% of US students who start a bachelor's finish within six years. Once fixed, "degree by 30" leaves the held-out set and becomes a tuned target. | NCES graduation rates; Chetty et al. 2017 on college access by income |
| 9.2 ★ | Smoking that persists | Uptake in the teens, quitting attempts and relapse, so adult prevalence holds; today too many quit or too few start. | CDC MMWR 73(29) on cessation; uptake before 18 |
| 9.3 | Replacement held-out targets | Three new untouched rates, verified on the source page, e.g. obesity prevalence, share living alone at 65+, adult volunteering. | CDC NHANES; Census; BLS (verify each) |
| 9.4 | Depression's real levers | The sweep shows triggers drive onset. Make the trigger weights explicit constants, include them in the sweep, and calibrate those rather than the base hazard. | `tools/sensitivity.py` |
| 9.6 | The sex gap in lifespan | Both sexes pass their ranges (men 76.2, women 78.3, 400 lives), but the gap is 2.1 years against a real 5.4 (NCHS Data Brief 492). Find which causes carry the male excess (heart disease, accidents, suicide, alcohol), and add the gap itself as a target. | NCHS Data Brief 492 |
| 9.5 | Sweep at a scale that can see | Rerun the sweep with 400 lives per arm on the constants that matter (triggers, layoff rate, divorce hazard), overnight through `tools/check_all.py`. | — |

## Round 10: round 4 continued: a society, not just a region

Round 4 steps 1–2 (genes, traits) are done. These are steps 3–5 of `round 4(FINAL ROUND).md`, in its order.

| # | Item | What done looks like |
|---|---|---|
| 10.1 ★ | `society.py` | About 25 society archetypes: laws, norms, welfare, policing, religion's place. Region keeps the geography; society sets the rules a life is judged by. |
| 10.2 | Region-only events | Monsoon floods, conscription, military service, exam-season suicides, land disputes: each tied to the society where it happens, each with a rate. |
| 10.3 | `identity.py` | Orientation and gender identity, discovery and coming out, and how family and law respond. Rates by generation, from published surveys only. |
| 10.4 | `groups.py` | Overlapping memberships (class, caste, religion, migrant status, disability) and what each costs or gives in each society. |
| 10.5 | Population report v2 | Per-society and per-group targets, each with its source, reported with intervals. |

**Round 10 built, not run (2026-12-04).**
- **`society.py`.** 39 archetypes across the 11 regions, drawn within the region. Their levels are judgement,
  each naming the index to check it against. It also holds the society-only events: conscription, the exam year,
  monsoon floods, land disputes, caste slights and nearby violence.
- **`identity.py`.** Orientation and gender identity. Whether he names it depends on his generation, acceptance
  and the law. Coming out now lives here only; prejudice.py reads it. Transition steps are gated by family, law,
  care and money, and easing and detransition are real paths. Text pronouns are not changed yet.
- **`groups.py`.** Eleven memberships with structural costs that stack, plus hiring barriers.
- **Population report v2.** Identity targets for North America (9% LGBTQ+, 0.8% transgender) and life
  expectancy by society and by group, with intervals. No per-society targets yet.

## Round 11: the psychological phase begins

**Built, not run (2026-12-04).**
- **`psyche.py`.** It holds:
  - nine schemas, built from events and answered through our own items
  - approach or avoidance coping, learned from what worked
  - life stories at 18, 30 and 50, with redemption and contamination counted in the record and in any told story
  - self-concept clarity from the yearly self-model
- **`features.py`.** The round 3 B1 sparse autoencoder and schema matching, tested on planted features.
- **Blocked on a trained life:** scoring his network's own story and answers, and running the dictionary on his
  hidden states. trainer.py is not wired to either yet.


The life is rich enough; the question moves inside him.

| # | Item | What done looks like | Source |
|---|---|---|---|
| 11.1 | Schemas from experience | ACEs, beliefs and the unconscious feed a small set of early maladaptive schemas (e.g. abandonment, defectiveness), each measurable in his answers. | Young's schema therapy model (check the schema list) |
| 11.2 | Coping styles | Approach vs avoidance coping, chosen per situation and shaped by what worked before. | Lazarus & Folkman |
| 11.3 | Narrative identity | At ages 18, 30 and 50 he tells his life story; score redemption vs contamination sequences against his real record. | McAdams |
| 11.4 | Self-concept clarity | A probe that asks who he is at intervals and scores how consistent the answers are. | Campbell et al. 1996 |
| 11.5 | Inside the network | Round 3 B1's feature dictionary, used to look for these schemas in his hidden states. | Towards Monosemanticity (2023) |

---

## Order

1. **9.1 and 9.2**, then **9.3**, so the held-out set is restored at once.
2. **9.4 and 9.5** overnight.
3. **Round 10** in its own order. Every module passes the population report before the next one starts.
4. **Round 11** once round 3's real laptop-sized life has run long enough to talk.

## Run next

Today's work is code only. To see which change moved which rate, run the population check commit by commit:

1. **Baseline:** `6d024a8` (round 9.2, measured at 400 lives: 28 of 31 targets inside their range).
2. **Round 9 fixes:** `34dbf49`. Expect cancer deaths back under 24%, a gap of 4-7 years, and the six held-out rates.
3. **Round 10:** `f468970` (society), `333bebe` (identity), `2433fe4` (groups), `c6798c9` (report v2). Watch
   depression and allostatic-load rates: identity now draws a 22% disposition (the old draw was 10%), and closeted
   and rejected lives carry extra load. The group costs add load too, though poverty and sex carry none, since
   money stress and the depression triggers already count them.
4. **Round 11:** `c553a15` (psyche in the monthly step) and `4b8d77a` (schema thoughts). Coping moves anxiety and
   allostatic load a little; expect small shifts in depression.
5. **Rounds 12-13:** the commits listed in `round12.md`, in order; then **rounds 14-20** in `round14.md`.
6. **Overnight:** `python tools/check_all.py --sweep 400` runs the full tests, the population check and the 9.5 sweep.
