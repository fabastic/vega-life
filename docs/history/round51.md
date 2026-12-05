# Rounds 51–100: each society lived in full, a deeper inner life, and the evidence to judge it

Written 2026-12-04, after rounds 9–50 were built but not run (`RUNBOOK.md`). Rounds here are larger: each is a theme
with several pieces. They are still code and tests only, with one commit per piece so a population run can trace
every change. Rounds that change outcomes are marked ⚑. Country figures come from the World Bank WDI API, read on
2026-12-04 (`vegalife/worlddata.py`); the tobacco-use and UHC series are not served there.

## Part A: the country in every life (51–67)

| # | Round | Pieces |
|---|---|---|
| 51 ⚑ | Health by country | Suicide follows the country's male and female rates; alcohol misuse follows litres per head; type 2 diabetes follows the country's prevalence. Each is compared in the report. |
| 52 ⚑ | Work by country | Job loss and job finding follow the country's unemployment; care access follows health spending (standing in for the missing UHC index). |
| 53 ⚑ | Place and connection | The first phone arrives as the country's internet use allows; rural life follows the urban share; the report shows how old the population is. |
| 54 | Country scorecard | One table per society: simulated against country on every indicator, with a share within range. |
| 55 | Sweep and ledger II | Every constant from rounds 14–53 is in the sweep. `tools/ledger.py` lists every value marked judgement in the code. |
| 56 ⚑ | Retirement by society | Pension age and old-age income follow the welfare level; late-life work where pensions are thin. |
| 57 ⚑ | Elder care by society | Living with grown children where that is the norm; care homes where it is not. |
| 58 ⚑ | Faith by society | Faith set from the society's level as well as the region's; secularisation by generation; conversion and loss of faith. |
| 59 ⚑ | Family law by society | Divorce hazard follows how tight the society is and its law; custody after separation. |
| 60 ⚑ | School systems | The exam year ties to the schooling stage; cram schooling costs money and sleep; exam pressure links to anxiety. |
| 61 ⚑ | Crime and policing | Victimisation scales with the homicide rate; police contact and prison by society. |
| 62 ⚑ | Migration routes | Destinations by society, deskilling on arrival, money sent home and returning. |
| 63 ⚑ | Climate and disaster | Floods, heat waves and drought by region and decade. |
| 64 ⚑ | Paying for care | Out-of-pocket care costs where health spending is low, and medical debt in the US. |
| 65 ⚑ | Gender at home | The split of housework and care follows how equal the society is; harassment at work. |
| 66 ⚑ | Childhoods | Child labour, schooling access and early marriage where they still happen. |
| 67 ⚑ | Old age | Dementia care at home or in an institution, by society. |

## Part B: the inner life, deeper (68–80)

| # | Round | Pieces |
|---|---|---|
| 68 | Emotion regulation | Reappraisal against suppression (Gross), learned like coping; suppression costs load. |
| 69 | Self-esteem | A self-esteem trajectory that rises to about 60 and then falls (Orth & Robins, direction). |
| 70 | Life satisfaction | A 0–10 life ladder by age and society. |
| 71 | Purpose and regret | Goals set and met or abandoned; regrets counted near the end of life. |
| 72 | Trauma by society | Violence and disaster events feed PTSD, scaled by the society. |
| 73 | Moral life | Forgiveness or grudges; moral identity from his choices. |
| 74 | His network of people | Friend count over life in Dunbar-like layers; weak ties; how both meet loneliness. |
| 75 | Conflict in love | Gottman's styles from attachment; contempt predicts separation. |
| 76 | The parent he becomes | His parenting style from his own childhood, transmitted in part. |
| 77 | The next generation | A summary of his children's ACEs and outcomes. |
| 78 | Inequality check | The spread of wealth by society against the country's Gini. |
| 79 | Poverty check | Share in poverty by society against the country's headcount. |
| 80 | Body and habits | Exercise and diet from traits and place, feeding adiposity. |

## Part C: the network (81–85)

| # | Round | Pieces |
|---|---|---|
| 81 | Naming features | Each decade's dictionary features labelled by the life events of the months they fire most. |
| 82 | More probes | Probes for meaning, attachment and identity status on the same hidden state. |
| 83 | His speech | Vocabulary growth, type–token ratio and sentence length by age, from what he says. |
| 84 | Memory against record | Asked about his own past, scored against what happened. |
| 85 | Forgetting | How recall of old episodes fades with years, measured on his own answers. |

## Part D: experiments, pages and evidence (86–100)

| # | Round | Pieces |
|---|---|---|
| 86 | Society swaps | Five pairs of societies, each with intervals. |
| 87 | Cash transfers | A monthly income floor for a poor family, measured to 30. |
| 88 | A mentor at 14 | A mentor arm; measured on school, work and schemas. |
| 89 | Early education | A preschool arm. |
| 90 | Therapy access | Depression treated early against late. |
| 91 | Arena page: compare societies | A table of the swap experiments. |
| 92 | Life page: country | His society against its country. |
| 93 | Life page: inner life over time | Schema, mood and meaning over age. |
| 94 | New held-out targets | Indicators never used to set behaviour, held out. |
| 95 | Regional check | The simulated regions against World Bank regional aggregates. |
| 96 | Replicates for experiments | Seed blocks for arena results. |
| 97 | Bibliography | Rounds 51–96. |
| 98 | Run book v2 | The order to run every commit since `6d024a8`. |
| 99 | Consistency tests | Cross-module checks (every society has data, every judgement constant is named). |
| 100 | Round 100 audit | What is checked against data, what is judgement and what is untested, in one table. |

## Commits

All built 2026-12-04, none run. Run order: `RUNBOOK.md` section 6. Commits are in the git log, from `d104302` to `0622fb2`.

## Round 100: the audit

The audit covers rounds 9–99, sorted by what stands behind each part.

| Kind | Parts | What stands behind them |
|---|---|---|
| **Inputs read from data (outcomes not yet run)** | smoking quit and relapse rates; university path; held-out targets; suicide rate and sex ratio; per-society life expectancy, child deaths, fertility, women's work, tertiary, sex gap, suicide, alcohol, diabetes, unemployment, internet, health spending, Gini, poverty | MMWR 73(29), Hughes 2008, NCES, CCRC, Pew, NIDCD, Rein 2022, NIDCR, NCHS DB 492 and 572, Gallup, Williams, World Bank WDI (read on the day) |
| **Directions from literature, sizes judgement** | schemas, coping, distortions, resilience measure, identity status, attachment, defences, meaning, generativity, values, maturation, emotion regulation, self-esteem, warming, Gottman link | named in each docstring; listed by `tools/ledger.py` |
| **Pure judgement** | society levels other than violence; customs; group costs; pension and coresidence; crime and divorce slopes; child labour and early marriage; remittances; exercise and diet terms | the ledger and `RUNBOOK.md` section 3 and 6 |
| **Built, tested only on synthetic data** | feature dictionary and naming; compare minds; age, schema and psyche probes; speech and recall; repeat agreement; answer scoring; data budget | need a trained life past 18 on this code |
| **Not built** | a place probe across lives; official regional aggregates; tobacco and UHC by country (not served); pronouns beyond he/she/they | — |

**Test state:**
- **Round 50 code:** the full suite gave 260 passed and 2 failed. Both failures came from mid-run loading while files were being edited, and both pass on rerun.
- **After round 50:** the round tests, the consistency tests and the tooling tests pass. The full suite has not been rerun since round 50.

## Mega round 2: going back over every round's details (2026-12-04)

A pass over rounds 9–100, looking for rules that do not do what they say or imply implausible lifetime rates. Each fix
is a commit of its own and is built, not run.

| Fix | Commit | What was wrong |
|---|---|---|
| Lifetime rates of customs | `853c079` | Work abroad implied about 42% of men in sending societies, now 5–10%. Withdrawal (hikikomori) used a monthly rate ×12 in a yearly draw, so about 70% of young people in Japan; now about 2–6%. Child labour reached 68% of poor children, now about 30%. |
| Caste slights | `853c079` | They applied to everyone in a caste society, not only lower-caste lives. |
| Lifetime-rate tests | `48b0f68` | New tests hold the customs to plausible lifetime shares. The child-labour test now looks across twelve lives. |
| Why society levels stay judgement | `4af7d2f` | The World Bank proxies were tried and rejected: health spending ranks the US first for welfare, and women's work ranks Nigeria above Norway for equality. |
| Living with family | `ebe4b64` | "His son's family" assumed a son. |
| Schema test | `1e29d9e` | The old test never touched the hazard. The new one runs twin copies of a life on the same random draws. |
| Reappraisal and rejection | `f0244a6` | Both changed states that are recomputed every month (mood, felt loneliness), so they did nothing. They now act on anxiety and base loneliness, which fade and persist. |
| Emigration and identity | see the log | After emigrating, his identity kept his birth country's acceptance and law. |
| Early education | see the log | It acted at ages 3–6, before school factors work. It now runs from 5 to 8 and says it stands in for preschool. |
| Attachment shares | see the log | They had become 48/42/10 (secure/avoidant/anxious); now 53/23/22 on 60 lives, near Hazan & Shaver's 56/25/19. |

The rest of the pass found nothing to change. For example, community support and peer isolation move toward their
targets slowly, so their pushes last.

## Communication, speed and more detail (2026-12-04, after mega round 2)

**Talking to him:**
- **Generation caches keys and values** (`4e237b1`). A chat reply on the processor took 5.5 s and now takes 0.8 s, still with six candidates. Greedy output is identical to the old path. Prompts that do not fit the 512-byte context keep the sliding-window path.
- **Chat reliability** (`5a4348a`, `4c7c3a9`, `4dd70fb`):
  - a failed reply now reaches the page under the message's own id, with the reason, instead of a three-minute wait
  - a live life and a woken checkpoint share one "on his mind", with his strongest schema
  - replies end at the next speaker tag
- **Side effect on the trainer:** the inner voice and babble use the same generation. Their numerics can differ slightly from before, so sampled text after this commit is not byte-identical to older runs.

**Parts talking to each other** (`7b12f69`, `20ee7da`): new wiring tests run whole lives and check that:
- identity, prejudice and groups agree about coming out
- society follows him when he emigrates, and so do his identity's acceptance and law, his mental-health stigma and his hardship rates (the last two were still on his birth region and are fixed in `20ee7da`)
- every field the life page reads is sent

**More detail fixes:**
- **Transition steps** (`0992bd4`): a step the law blocked (a legal change of gender) used to block hormones and surgery too. Hormones and surgery are also slower now (about 5% and 1% a year where open).
- **Women working abroad** (`e4cd237`): women now go from Manila and Jakarta, as domestic workers.
- **Exam year** (`e4cd237`): it comes only to teenagers still at school.
- **Women's call-up** (`c0a3168`): women are called up in the Nordic societies.
- **Smoking by sex** (`35112e1`): uptake differs by sex and is rare for women in tight societies. Re-centred so adult smoking stays near the target: 11.2% on 300 lives, from a smoking diagnostic script, not the population check.

## More on him (2026-12-04, after the publishing work)

Built, not run. All of these change his life and need the population check:
- **Identity by generation** (`cda60fe`): his generation now decides whether he names his orientation, not only when. On North American lives at 30, 0.4% of those born in 1950 identify, and 18.7% of those born in 2010.
- **Friends as an adult** (`fc06a9a`): he makes friends at university, at work and through his family, and friendships deepen with time. Through adulthood he has about 1–1.4 close friends and 5 in all on 40 lives; before, he had under one close friend. Watch loneliness and depression.
- **Values that act** (`2ad6b15`): benevolence tilts volunteering, and tradition tilts religious practice.
- **Hobbies** (`f46af61`, new `hobbies.py`):
  - taken up from what he liked at school, and practised
  - paused by long hours or a baby, taken up again later
  - they ease chronic stress, and group hobbies bring community
  - about 2 active at 60
- **Grief after losses** (`9251518`): resilience is now read from the course his grief actually took, beside the mood measure. On 12 lives it was 57% resilient, 35% recovering and 8% prolonged, close to the pattern Bonanno reported.
- **Wording** (`1dff4f2`): the daily cannabis line now states what happens, not a verdict.

**The hybrid objective (round 3 A2), built off** (`git log --grep "Hybrid objective"`):
- **What it is:** GPT-BERT's masked next-byte prediction (Charpentier & Samuel 2024, arXiv 2410.24159, read on the arXiv page), beside plain next-byte prediction, in the same network:
  - a share of language steps hides 30% of bytes, falling to 15% by 30, with PAD standing in for the mask
  - those steps let attention see the whole sequence
  - the byte at k+1 is predicted from position k
- **What is not settled:** the paper does not say in words that masked batches use full attention; that is our reading of its figure. It reports beating the 2023 winner, not winning 2024.
- **To try it:** set `"sim": {"hybrid_masked_share": 0.94}` in a new life's config (their final model's 1 causal to 15 masked), and compare it with a plain life on the same seed. The default is 0, so no existing run changes.

**Talking practice (round 3 A3), built off:**
- **What it practises:** small talk while he is small ("Who is your best friend?"), explaining how he feels and why at 8-14, and comforting a friend as an adult.
- **How it is scored:** the right person (0.4), a fitting feeling or comforting word (0.3) and the real reason (0.3), all read from his life.
- **To switch it on:** set `"sim": {"talk_practice": true}`. BabyLM found ordering by difficulty alone rarely helps, so treat it as an experiment against a plain life.

**More from round 3's list:**
- **Poverty passing down (C2):** the slope of his income rank at 35-44 on his family's rank is now a held-out target, `income_rank_slope`. The source is Chetty et al. 2014; the NBER abstract says a 10 percentile rise in parent income goes with a 3.4 percentile rise in the child's. A diagnostic on 288 lives gave 0.314, and no rule was set to reach it.
- **The housing ladder (C8):**
  - renting when he leaves home, and buying with a deposit; the mortgage cost falls over the years and equity builds
  - eviction after a year of strain, and repossession
  - on 80 lives, 63% own at 45 (US rates for that age are near 60%, not checked), and about 9% are ever evicted
  - ownership at 45 is reported with no target
- **The workplace (C8, `workplace.py`):**
  - a boss with each job: 15% harsh, 35% supportive, the rest ordinary (judgement; abusive supervision near one in seven in Tepper 2007, not checked)
  - a harsh boss wears him down and some people quit; a supportive one eases burnout and teaches
  - colleagues can become friends; there are rows at work

**Things that listened but never heard (a key audit):** several parts waited for event keys that no module emits. They looked wired up and did nothing:
- **Generativity** waited for "volunteer", but seasons tags its moments "joy" or "sorrow". It now reads the seasons' own counts, so volunteering and grandchildren count.
- **Identity status** waited for "abroad", "emigrated" and "faith". It now reads the keys that exist plus the texts of leaving and of faith.
- **The abandonment schema** waited for "loss"; deaths arrive as "death".
- **Beliefs and grudges** waited for "assault", "prison", "debt" and "war", but hardship events all arrive keyed "hardship". Events now carry their kind, and beliefs and grudges read it, so being assaulted or imprisoned finally changes what he believes.
- **A new test** fails if the psyche listens for a key that nothing emits over 15 lives.

**The life page (`ui/life.html`):** "Where he stands" now shows his boss and colleagues, and whether he owns or rents.

**A grammar test (round 7.1, `tools/blimp.py`):** BLiMP-style minimal pairs, scored by which sentence his network
finds more likely, reported by phenomenon. It reads and scores only. BLiMP's data is not in the repo; put its
`.jsonl` files in a folder and pass the folder. A test checks the scorer on a tiny model trained on one sentence.

**The full suite, and PTSD (2026-12-05):** 297 passed and 1 failed. `test_rates_match_surveys` found PTSD in 15 of
60 lives against a ceiling of 20%. A bisect showed drift, not one cause: 9 at `e5369a9`, then 11, 13 and 15 as
unrelated changes shifted later random draws. Two triggers were not PTSD-grade trauma under DSM-5 criterion A, and
now are not triggers: heat waves and wildfire smoke, and hearing gunfire streets away. Floods, storms, assault and
war still are. Now 11 of 60 on the test seeds and 21 of 120 overall, still well above the US 6.8%; see the run book.
A hobby milestone's effect on identity was recorded but never applied; that is fixed too.

**Grandparenting as a role (C8):** he looks after the grandchildren regularly, more where families live together. It eases loneliness and counts toward generativity. On 30 lives, 64 such moments across 12 grandparents.
