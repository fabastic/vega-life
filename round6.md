# Rounds 6–8: from "matches the numbers" to evidence that holds up

Written 2026-12-03, after a /goat comparison with professional work in two fields: life-course microsimulation, and
language models trained on child-sized data. Round 4 steps 3–8 (society, identity, groups) are still to do. These
rounds can run beside them, because they test what exists rather than adding more life.

## Where Vega Life stands against the professional bar

**References checked on 2026-12-03:**
- **Future Adult Model (FAM) validation.** Tysinger, USC Schaeffer Center. *International Journal of Microsimulation* 13(3), 2020. https://microsimulation.pub/articles/00225
- **OpenM++ and Statistics Canada's microsimulation engine.** https://openmpp.org/ and https://www.statcan.gc.ca/en/microsimulation/index
- **Findings of the Second BabyLM Challenge.** Hu et al., CoNLL 2024. arXiv:2412.05149, with the evaluation pipeline at https://github.com/babylm/evaluation-pipeline-2024
- **Generative Agents.** Park et al., UIST 2023. arXiv:2304.03442

**Supporting only (partly verified):**
- Vong et al., *Science* 2024: a model trained on one child's head-camera video.
- Eddy et al., ISPOR-SMDM 2012, on model validation.
- Park et al., arXiv:2411.10109: simulated people scored against real people's held-out survey answers.

**What they do that we did not:**
1. **Uncertainty.** We reported single numbers with no interval. This is **now partly fixed**: the population report gives a 95% bootstrap interval and a pass / near the edge / unsure / fail status for every rate (`tools/population.py`).
2. **Out-of-sample and external validation.** Every target we check is one the simulator was tuned to.
3. **Splits by group.** Targets mix the sexes and mix US with worldwide figures.
4. **A standard test for the model.** We measure the loss on his held-out speech only. BabyLM uses BLiMP with released baselines.
5. **Ablations with repeated seeds**, showing which parts matter.

---

## Round 6: validation that holds up

| # | Item | What done looks like | Source |
|---|---|---|---|
| 6.1 ★ | Replicate intervals | Done in part: bootstrap 95% intervals and status per rate. Still to do: 5–10 separate seed blocks, to show seed-block spread as well as sampling spread. | OpenM++ replicates; FAM's bootstrap × runs |
| 6.2 ★ | Held-out targets | A held-out set (built as `HELDOUT` in `tools/population.py`) of about 10 published rates that no tuning step ever reads (e.g. teen birth rate, divorce by 10 years of marriage, smoking prevalence by 45), reported separately. | FAM's out-of-sample test |
| 6.3 | Sex-split targets | Affairs (20% of men, 13% of women), life expectancy and causes of death checked for each sex. | GSS; CDC |
| 6.4 | Source table | Each target's population, year, sex and URL in one table; fix any mixed US/world targets. | Eddy et al. 2012 (transparency) |
| 6.5 | Sensitivity sweep | Move each calibrated constant ±20% and record which rates move. That tells us which constants the model hangs on. | standard microsimulation practice (unverified source) |
| 6.6 | Regenerate the stale report | `runs/_population/report.md` is from 2026-11-15; rerun it with intervals. | — |

## Round 7: the raised model on a standard test

| # | Item | What done looks like | Source |
|---|---|---|---|
| 7.1 ★ | BLiMP at ages 6, 12, 18, 30 | Convert checkpoints to a form the BabyLM pipeline reads and score BLiMP and its supplement. | BabyLM 2024 pipeline |
| 7.2 ★ | Age curve against words heard | Plot his BLiMP score against the bytes and words he has heard, with BabyLlama and LTG-BERT at the same word budgets. | BabyLM 2024 baselines |
| 7.3 | Early word test | A text-only four-choice word test at ages 2–5. Adapting Vong 2024's picture test to text is our idea, not theirs. | Vong et al. 2024 (partly verified) |
| 7.4 | Spread across seeds | Three or more seeds per profile, with the spread reported. | BabyLM practice |
| 7.5 | Data budget check | Words heard per parameter at each age, against the roughly 20 tokens per parameter rule. | round 5 D1; Hoffmann et al. 2022 |

## Round 8: ablations and a ceiling

| # | Item | What done looks like | Source |
|---|---|---|---|
| 8.1 ★ | One-at-a-time ablations | Growth, critical periods, verifiable rewards and the speech factors each switched off, three seeds per arm, one report. | Generative Agents' ablations; `expansionplan.md` 4.3 |
| 8.2 | His own repeat agreement | The same survey questions asked a month apart: how often he gives the same answer. That is his ceiling. | Park et al. 2024 (preprint) |
| 8.3 | Answers against his life | Score his survey answers against his simulated life record, as a share of that ceiling. | Park et al. 2024 |
| 8.4 | Predicting held-out lives | Train on some lives and predict depression and divorce in others, reported as AUC. | FAM's per-person accuracy |

---

## Order

1. **6.2 held-out targets and 6.3 sex splits** come first. They need only the CPU and make every later claim stronger.
2. **7.1 and 7.2** run beside round 3's real laptop-sized life (GPU).
3. **8.1** once the experiment runner (`expansionplan.md` 4.3) exists.
