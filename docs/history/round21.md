# Rounds 21–50: real data for each society, a report that can see it, a fuller psyche, and tools for the network

Written 2026-12-04, after rounds 9–20 were built but not run (`round9.md`, `round12.md`, `round14.md`). Code and
tests only; nothing starts a run. Each round is small on purpose: with thirty rounds stacked before the first population
check, every behaviour change must be traceable to one commit. Rounds that change outcomes are marked ⚑.

Data source for rounds 21–29 is the World Bank WDI API, read on 2026-12-04 for each society's representative country
(`society.COUNTRY`). The WHO service coverage index (SH.UHC.SRVS.CV.XD) is no longer served there, so care access is
not set from data.

| # | Round | What done looks like |
|---|---|---|
| 21 | World data table | `vegalife/worlddata.py`: fertility, under-5 mortality, women's labour force participation, tertiary enrolment and life expectancy by sex for the 35 countries, with indicator codes and years. |
| 22 ⚑ | Child deaths by society | Under-5 deaths follow the country's rate. The adult multiplier from round 14 is reduced by the years the child deaths already explain, so they are not counted twice. |
| 23 ⚑ | Fertility by society | The chance of a child scales with the country's fertility rate against the average. |
| 24 ⚑ | Women's work by society | A woman's chance of finding work scales with the country's female participation rate against the average. |
| 25 ⚑ | University by society | Outside North America, wanting a degree scales with the country's tertiary enrolment against the US's. North America is unchanged, so round 9.1 holds. |
| 26 ⚑ | The sex gap by society | Men's extra hazard follows each country's own gap in life expectancy (Russia 10.6 years, the US 4.9). |
| 27 | Report: fertility and child deaths by society | Children per woman and deaths before 5, against the country's figures. |
| 28 | Report: causes of death by sex | One table of each cause's share for men and for women. |
| 29 | Report: life expectancy by sex and society | Against the country's male and female figures. |
| 30 | Report: identity by generation | LGBTQ+ identification for lives born 1995 or later against those born before 1975, in North America (Gallup 2025: 23% of under-30s, 3% or less over 50). |
| 31 | Report: the psyche | Schema prevalence, coping share, identity statuses and resilience shares, as distributions (no targets). |
| 32 | Adult attachment | Secure, anxious or avoidant in adult love, from his childhood attachment and schemas (Hazan & Shaver 1987). |
| 33 | Defences | Mature or immature defences, maturing with age and strained by load (Vaillant). |
| 34 | Meaning in life | Presence of meaning and search for meaning (Steger 2006), from bonds, work, faith and generativity. |
| 35 | Generativity | Care for the next generation at midlife, from children, mentoring and volunteering (Erikson; McAdams). |
| 36 | Values | Schwartz's ten basic values, from traits and society. |
| 37 | Personality maturation check | A test that conscientiousness and agreeableness rise and neuroticism falls from 20 to 60 (Roberts et al. 2006, direction only). |
| 38 | Loneliness by age | Report the loneliness curve over age (no target). |
| 39 | Psyche in the status file | Status, distortions, resilience, attachment, meaning and values in the trainer's status for the pages. |
| 40 | Dictionary each decade | The trainer keeps a buffer of his hidden states and fits the feature dictionary at each decade, saving the features that match his schemas. |
| 41 | Probes for age and place | Ridge probes for his age and his region on the same hidden state (round 3 B2). |
| 42 | Compare two minds | `tools/compare_minds.py`: which dictionary features differ between two arms (round 3 B3). |
| 43 | His own repeat agreement | The schema items asked twice, a month apart, at 18, 30 and 50; agreement is his ceiling (round 8.2). |
| 44 | Data budget | `tools/budget.py`: words heard per parameter at each age, from a run's status (round 7.5). |
| 45 | Scoring his answers | `tools/psyche_score.py`: his told story and "who are you" answers against the simulator's truth. |
| 46 | Experiment: learning to cope | At 12, coping practice tilts him toward approach; schemas and depression measured to 30. |
| 47 | Experiment: work abroad | The same young man leaves for contract work or stays; wealth, loneliness and family measured. |
| 48 | Life page: the inner life | Identity status, distortions, resilience, attachment and meaning on the life page. |
| 49 | Bibliography | Every source rounds 14–50 used, checked or not. |
| 50 | Run book | `RUNBOOK.md`: the commit-by-commit order to run tomorrow, what each round should move, and every judgement constant, in one place. |

## Commits

All built 2026-12-04, none run. The order to run them, and what each should move, is in `RUNBOOK.md`.
- **Rounds 21-26:** `9d86f44`, `f6cee3d`, `b4c4892`, `d2ac853`, `ebeff71`, `bc42e56`.
- **Report v3 (27-31):** `ddb5b82`.
- **Psyche (32-37):** `96388af`, `23956d1`.
  - The model had no personality maturation (24 lives: conscientiousness 0.431 to 0.436 from 20 to 60), so round 37 added a drift (`psyche.MATURE`).
  - Avoidant attachment came out at 4%, so its weight was raised (judgement).
- **Loneliness by decade and status fields (38-39):** `bec9689`, `2f839f8`.
- **Network tools (40-45):** `fdffa23`, `9aed49b`, `936c055`, `c3d451d`, `2fec789`. A place probe needs many lives, so only the age probe is built.
- **Experiments (46-47):** `47cc57b`, `af14838`. Loneliness while abroad had been recomputed away, so it is now applied monthly.
- **The rest:**
  - life page (48): `d4f4295`, checked on a local preview
  - bibliography (49): `92c5b58`
  - run book (50): `RUNBOOK.md`
