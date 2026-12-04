# Rounds 12–13: make the new layers honest, then wire them into the raised life

Written 2026-12-04, after rounds 10 and 11 were built (see `round9.md`). Both rounds added layers whose numbers are
mostly judgement, and pieces that do not yet reach each other: orientation does not choose a partner, a transition
does not change his pronouns, and schemas form but change nothing. Round 12 closes those gaps and checks the society
numbers against real data. Round 13 connects the psychological phase to the network and the pages. Nothing here
needs the GPU or starts a run.

## Round 12: close the gaps rounds 10–11 left

| # | Item | What done looks like | Source to check |
|---|---|---|---|
| 12.1 ★ | Partners follow orientation | A gay or lesbian life's partners are the same sex, and a bisexual life's are either. Where the law forbids it, the partnership stays hidden. | — |
| 12.2 | Pronouns follow a transition | After social transition, the events of his life are written in the pronoun that matches. Non-binary pronouns are listed as not done if `in_voice` cannot carry them. | — |
| 12.3 ★ | Schemas change the life | Schema strength becomes a named depression trigger (`DEP_TRIGGERS["schemas"]`), in the sweep, labelled judgement until a meta-analytic effect is checked. | a meta-analysis of schemas and depression (verify one) |
| 12.4 ★ | Society numbers checked | Homicide rate and life expectancy for each society's representative country, read from their source pages, replace the judgement levels where they can. | UNODC / World Bank homicide; World Bank life expectancy |
| 12.5 | Per-society targets | Life expectancy by society gets its checked target in the report, and the same "unsure" logic as every other rate. | the 12.4 figures |

## Round 13: the psychological phase reaches the network and the pages

| # | Item | What done looks like |
|---|---|---|
| 13.1 ★ | Schemas in the probe | `trainer.py` passes his schema strengths to the cortex probe beside mood and worry. At 18, 30 and 50 it asks him the schema items and the "who are you?" question and saves his answers for `psyche.story_score` and `clarity_of`. This only changes code: no run is started. |
| 13.2 | The life page shows the new layers | His society, identity timeline, groups and schema strengths on `ui/life.html`, in the page's existing style. |
| 13.3 | Compare two societies | An arena experiment: the same seed born into two societies of one region, with the outcome differences reported with intervals. |
| 13.4 | Bibliography | Every source rounds 9–13 used goes into `bibliography.md`, marked checked or not checked. |

## Order

12.1, 12.2 and 12.3 first: they are code and tests. Then 12.4–12.5, which need the source pages read. Then round 13.
Every item is "built, not run" until the population check runs on it; the commits are listed here as they land.

## Commits

