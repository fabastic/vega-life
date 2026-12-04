# Rounds 14–20: society reaches the body, the life widens, and the evidence catches up

Written 2026-12-04, after rounds 9–13 were built but not yet run (`round9.md`, `round12.md`). Each round below answers
something those rounds left open. As before, this is code and tests only: nothing starts a run. Every item is
"built, not run" until the population check runs on it; commits are listed at the end as they land.

## Round 14: society reaches the body and the purse

Round 12.5 showed it: a life in Lagos lives about as long as one in Oslo, because mortality is set by region and
health, not by society.

| # | Item | What done looks like | Source |
|---|---|---|---|
| 14.1 ★ | Mortality by society | A hazard multiplier per society, set from its country's life expectancy against the US's, with the Gompertz slope. Lagos should fall toward 55 and Japan rise toward 84. | World Bank (round 12.4) |
| 14.2 | Welfare softens money stress | Losing a job hurts less where the safety net is strong: the money-stress push after a layoff scales with `1 - welfare`. | judgement; OECD to check |

## Round 15: more of the society-only life

The 10.2 list was longer than the five events built.

| # | Item | What done looks like |
|---|---|---|
| 15.1 | Marriage arranged by family | Where `arranged` is high, the first partner is often introduced by the families. A dowry negotiation happens where that custom holds. |
| 15.2 | Work abroad and money home | Gulf migration from South Asia, the Philippines and North Africa: years away, remittances, a family on the phone. |
| 15.3 | Family obligations | "Black tax": the expectation to support the wider family once he earns, as a money drain in some societies. |
| 15.4 | Withdrawal | Hikikomori: months shut in a room, in Japan and Korea, more likely after failure and with social isolation. |

## Round 16: the male excess, cause by cause

Round 9.6 closed the lifespan gap between the sexes with one hazard ratio. This round names the causes.

| # | Item | What done looks like | Source to check |
|---|---|---|---|
| 16.1 ★ | His own suicide risk | The protagonist can die by suicide. Risk rises with depression, alcohol, hopelessness and access to means; men's rate is several times women's. The share of deaths is a target. | CDC WISQARS or NCHS: suicide rate by sex |
| 16.2 | Accidents by sex | Fatal accident attribution leans male, as the road model already does. | NCHS: unintentional injury by sex |
| 16.3 | A smaller `SEX_HR` | With named causes carrying part of the gap, the flat hazard ratio shrinks to what they leave unexplained. | — |

## Round 17: the psyche deepens

| # | Item | What done looks like | Source |
|---|---|---|---|
| 17.1 | Identity status | Marcia's four statuses (diffusion, foreclosure, moratorium, achievement) from how much he explored and how much he committed, tracked from 12 to 30. | Marcia 1966 |
| 17.2 | Cognitive distortions | Each strong schema shows in how he reads an event: catastrophising, mind-reading, all-or-nothing, personalising. They are visible in his thoughts. | Beck; Burns |
| 17.3 | Resilience | How fast his mood comes back after a hard event, measured from the life, not set as a trait. | Bonanno 2004 (trajectories) |

## Round 18: evidence that holds up (round 6 and 8 leftovers)

| # | Item | What done looks like |
|---|---|---|
| 18.1 ★ | Replicate seed blocks | `population.py --blocks 5` runs five separate seed blocks and reports the spread between blocks beside the bootstrap interval (round 6.1). |
| 18.2 | Source table | `tools/sources.py` writes one table of every target's population, year and source from `TARGETS` and `HELDOUT` (round 6.4). |
| 18.3 | Predicting held-out lives | `tools/predict.py` fits a simple model on some lives' childhoods and predicts depression and divorce in others, reported as AUC (round 8.4). |

## Round 19: experiments for the new layers

| # | Item | What done looks like |
|---|---|---|
| 19.1 | Family acceptance | The arena tells the same LGBTQ+ child's family to accept or to reject, and reports the difference in depression and load. |
| 19.2 | ACE dose and schemas | Zero against four adverse childhood experiences, with schema strength, coping and depression measured. |
| 19.3 | Structural costs off | The group-cost ablation: the same lives with `groups` costs set to zero. |

## Round 20: the voice and the pages

| # | Item | What done looks like |
|---|---|---|
| 20.1 | They | `voice.py` can write a life in "they", for non-binary lives after they say so. |
| 20.2 | Identity timeline | The life page lists when he knew, when he said it, and every transition step, with ages. |
| 20.3 | Round report | `round14.md` records what was built, what is judgement, and what to run in what order. |

## Commits

All built 2026-12-04; none run on the population check yet. Run in this order after round 13's commits (`round12.md`):

| Round | Commits | What to watch, and what is judgement |
|---|---|---|
| fixes | `cd37602`, `92b5899` | A life resumed from older code keeps the orientation older code drew; subjugation is fed only by a strict home and plain words of control. |
| 14 | `17f81d8`, `2f037ba` | Mortality by society: `Society.mortality()` is exp(0.085 × (76.3 − the country's life expectancy)). It runs from about 6.3× hazard in Lagos to 0.52× in a Japanese city, with zero mean in log terms. The overall average shifts a little: by Jensen, the mean hazard goes up. Expect per-society life expectancy to move toward its country, and the region effects already in `world.py` to double-count part of it. Unemployment benefit is 0.003 × welfare (judgement). |
| 15 | `ac3bea0`, `cf3d9a6` | Arranged marriage, dowry, work abroad, kin duty and withdrawal. The rates and the society each belongs to are judgement (`society.CUSTOMS`). Watch `ever_married` in South Asia: arranged marriages wed at once. |
| 16 | `4561dc9`, `083ba31`, `60a1821`, `a3f1ca1` | His own suicide risk, with `hardships.SUICIDE = 7e-6` set so the average adult lands near 14 per 100,000 a year (estimated on 12 lives: 11.3 at 5.5e-6). Men's risk is 4× women's (NCHS Data Brief 572: 22.3 against 5.6 in 2024). New targets are the share of deaths (1.6%) and men's share of suicides (80%). Accidents lean male about 2.5× (not checked). `SEX_HR` drops to 1.13. |
| 17 | `70c3261` | Identity status (Marcia), cognitive distortions and measured resilience. On 8 lives the statuses ran diffusion → moratorium → achievement, but resilience read as about 90% "resilient": mood in the model returns fast after blows. Bonanno's figure for real people after loss is lower, so this is a finding about the model's mood dynamics, not tuned away. |
| 18 | `577813d`, `f33b6e0`, `41a3a6a` | `population.py N --blocks 5`, `tools/sources.py` and `tools/predict.py N`. Each is tested on synthetic or tiny inputs only. |
| 19 | `4137364`, `5c16779` | The `family_acceptance`, `ace_dose` and `structural_costs_off` experiments, in population mode. Run them from the arena page. |
| 20 | `79483b4`, `08a94ce`, `8e404c4`, `c962e94` | "They" for non-binary lives after social transition. The verb agreement is a heuristic and will miss some irregular lines. The identity timeline is on the life page. |

**Still open after round 20:**
- The per-society levels other than violence are still judgement.
- Which causes carry the rest of the male excess, beyond suicide.
- Scoring his network's own story and answers needs a trained life that has reached 18.
- Nothing from rounds 9–20 has been through the population check; that is tomorrow's run.

**Fixed after the full test suite (2026-12-04).** On the round 20 code the suite gave 256 passed, 2 failed. Both
were caused by these rounds and are fixed; the two tests and the round 10–20 tests now pass (23 passed). The whole suite
has not been rerun since these two fixes.
- **Mean lifespan was 72.2, below the test floor of 73.** Society mortality had been centred on the average log
  hazard, which raised the average hazard. It is now centred on the average hazard itself (`society.MEAN_HAZARD`,
  1.217).
- **Allostatic load reached 1.0 by age 12.** Coping ran on every bad event, and each avoidance added 0.002. Now
  there is one coping choice a month, for the worst event, and avoidance adds 0.0005. Against no coping at all, it
  adds about 0.02–0.07 to the load by 40, on 3 lives.
