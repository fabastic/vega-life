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

