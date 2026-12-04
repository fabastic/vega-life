# Everything done so far, round by round

Vega Life raises a small language model inside a simulated life. This page lists every round, what it added and
where its full log is. **Status key:** rounds 1–8 were measured; everything after commit `6d024a8` (2026-12-04) is
**built and tested but not yet run through the population check**. `RUNBOOK.md` gives the order to run it.

| Round | Date | In one line | Log |
|---|---|---|---|
| 1 | 2026-10-30 | His mind, his conscience, the interface and the first calibrated life systems | `round1.md` |
| 2 | 2026-10-31 | Life events that change him, money, place, the network itself; 16 rates checked | `round2.md` |
| 3 | 2026-11-15 | Pronouns, history, parenting, childhood adversity, theory of mind | `round3.md` |
| 4 (steps 1–2) | 2026-11 | Genes and traits | `round4.md` |
| 5 | 2026-11-25 | The expansion list | `round5.md` |
| 6–8 | 2026-12-03 | Validation that holds up: intervals, held-out targets, sensitivity | `round6.md` |
| 9–11 | 2026-12-04 | Fixes from validation; society, identity, groups; the psyche | `round9.md` |
| 12–13 | 2026-12-04 | Gaps closed; the psyche reaches the network and the pages | `round12.md` |
| 14–20 | 2026-12-04 | Society reaches the body; male excess deaths; more psyche; evidence tools | `round14.md` |
| 21–50 | 2026-12-04 | World Bank data for every society; report v3; deeper psyche; network tools | `round21.md` |
| 51–100 | 2026-12-04 | Each society in full; the inner life; experiments; pages; the audit | `round51.md` |
| Mega round 2 and after | 2026-12-04 | Detail passes, faster chat, wiring tests, publishing preparation | `round51.md` |

---

## Rounds 1–3: one life, made real

**Round 1 (`round1.md`)**
- **Consciousness:** his thoughts each month, and a self-model (`conscious.py`).
- **A conscience:** guilt and pride after his own choices.
- **Communication training:** he is taught to talk about his life.
- **The interface:** a 3D brain map, factors in real units, and live cards for his relationships, schooling, phone and mental health.
- **The first calibrated life systems:** family, illness, hormones, the seasons of a life, hardships and faith, each against published figures.

**Round 2 (`round2.md`)**
- **Events with effects:** moments that only produced text now change his life.
- **Money and place:** money as a loop of pay, costs, stress and migration (`economy.py`); place as doses over years (`surroundings.py`).
- **Fixes:** to young adults' money, couples, the causes of death, short-sightedness and personality. Lasting change from an event now fades with a half-life of about 5 years.
- **Tools:** a population check of 16 rates against real ones (`tools/population.py`); the life story page (`/life`); what-if forks from the UI.

**Round 3 (`round3.md`)**
- **Pronouns everywhere** (`voice.py`), and an overnight test-and-check run.
- **Memory in chat** that is really his, and theory of mind (`tom.py`).
- **A world timeline** (`timeline.py`): recessions, a pay scar for starting work in one, and the Vietnam-era draft.
- **Parenting styles** (Baumrind), and an ACE score from the eight BRFSS categories (`ace.py`).

**Round 4, steps 1–2 (`round4.md`)**
- **Genes:** a genome with polygenic scores, inherited from parents (`genome.py`).
- **Traits:** every trait built from genes, environment and chance (`traits.py`).

**Rounds 5–8 (`round5.md`, `round6.md`)**
- **The expansion list.**
- **Validation that holds up:**
  - 95% bootstrap intervals on every rate, held-out targets reported apart, and sex-split targets
  - a sensitivity sweep (`tools/sensitivity.py`)
  - plans for a standard language test (BLiMP) and for ablations; the BLiMP scorer was built later
    (`tools/blimp.py`, data not included)

**Earlier in this work** (from the session record):
- the training dashboard and life pages rebuilt
- the brain, network and arena pages
- a security layer for the UI server
- the psychological experiment arena (`arena.py`)

---

## Rounds 9–11 (`round9.md`)

**Round 9: fix what held-out validation caught**
- **9.1, the path into university:**
  - course choice was biased toward courses built on few subjects; now corrected
  - the cost of study now uses family means, with a graded chance of being refused
  - a transfer route from two-year college to a degree was added
  - degree by 30 in North America rose from 2.8% to 30%
- **9.2, smoking that persists:** uptake mostly before 18, quit attempts and quits by age (MMWR 73(29)), and relapse (Hughes 2008). Adult smoking went from 6.5% to 12.5%.
- **9.3:** three new held-out targets: tinnitus, macular degeneration and tooth decay.
- **9.4:** the depression triggers named as constants.
- **9.5:** the sweep extended to layoffs and separation.
- **9.6:** a sex hazard ratio for the gap in lifespan between the sexes, now a target.

**Round 10: a society, not just a region**
- **Societies:** 39 archetypes (`society.py`), with society-only events: conscription, the exam year, floods, land disputes, caste slights, violence nearby.
- **Identity** (`identity.py`): orientation, gender identity, coming out, transition.
- **Groups** (`groups.py`): structural costs that stack.
- **Population report v2:** identity targets, and life expectancy by society and group.

**Round 11: the psychological phase**
- **The psyche** (`psyche.py`): schemas, coping, life stories at 18, 30 and 50, and self-concept clarity.
- **The feature dictionary** (`features.py`): a sparse autoencoder.

## Rounds 12–13 (`round12.md`)

- **12:**
  - partners follow orientation; marriage follows the law; pronouns follow a transition
  - schemas feed depression
  - violence by society from World Bank homicide rates, and life expectancy by society checked against its country
- **13:**
  - schema probes, and questions at 18, 30 and 50, in the trainer
  - the "Where he stands" panel on the life page
  - the two-societies experiment
  - the bibliography

## Rounds 14–20 (`round14.md`)

- **14:** mortality by society, from its country's life expectancy; unemployment benefit scales with welfare.
- **15:** arranged marriage and dowry, work abroad, kin duty ("black tax") and withdrawal (hikikomori).
- **16:** his own suicide risk, at the US rate and four times higher for men (NCHS); fatal accidents lean male.
- **17:** identity status (Marcia), cognitive distortions, and resilience measured from his mood.
- **18:** seed-block replicates, a source table, and predicting held-out lives (AUC).
- **19:** experiments for family acceptance, adversity dose, and structural costs switched off.
- **20:** "they" pronouns for non-binary lives, and the identity timeline.

## Rounds 21–50 (`round21.md`)

- **21–26:** World Bank data for each society's country (`worlddata.py`). It sets child deaths, fertility, women's work, university places and the sex gap in lifespan.
- **27–31:** report v3:
  - each society against its country
  - causes of death by sex
  - identity by generation
  - the psyche's distributions
- **32–37:** adult attachment, defences, meaning, generativity and values; personality matures from 20 to 60.
- **38–39:** loneliness by decade; psyche fields in the status file.
- **40–45 (the network):**
  - the dictionary is fitted each decade; an age probe
  - comparing two minds; repeat agreement
  - the data budget; scoring his answers
- **46–47:** experiments for coping practice and work abroad.
- **48–50:** the inner life on the life page, the bibliography, and the run book.

## Rounds 51–100 (`round51.md`)

**Part A, the country in every life (51–67)**
- **Health and work by country:** suicide by sex, alcohol, diabetes, unemployment, care access and phones.
- **The report and the sweep:** a country scorecard; the judgement ledger (`tools/ledger.py`).
- **Old age:** pensions and retirement; living with family or in a care home.
- **Faith by generation;** divorce, crime and policing by society.
- **Migration** under the new country's rules; warming weather extremes.
- **Money and care:** medical debt in the US; out-of-pocket care.
- **Gender and childhood:** housework by equality; child labour and early marriage.

**Part B, the inner life (68–80)**
- **Feelings and self:** emotion regulation, self-esteem and the life ladder.
- **Purpose and morality:** goals and regrets; forgiveness and moral identity.
- **People:** trauma by society; friends by age; conflict linked to attachment.
- **The next generation:** the parent he becomes, and his children's adversities.
- **Inequality and the body:** wealth Gini and money strain against the country; exercise and diet.

**Part C, the network (81–85)**
- dictionary features named by what they fire on
- probes for meaning and esteem
- his speech measures; recall of his own past, and forgetting

**Part D, experiments, pages and evidence (86–100)**
- **Experiments:** five society swaps, a cash transfer, a mentor, early education and therapy access.
- **Pages:** societies grouped on the arena page; his country and his inner life over the years on the life page.
- **Evidence:**
  - held-out correlations across societies; a regional check; seed blocks for experiments
  - consistency tests
  - the round 100 audit, sorting every part into checked, judgement or untested

## Mega round 2 and the detail passes (`round51.md`)

- **Rates that implied too much over a life:**
  - work abroad: was 42% of men, now 5–10%
  - withdrawal in Japan: was about 70%, now 2–6%
  - child labour: was 68% of poor children, now about 30%
  - caste slights now reach lower-caste lives only
- **Rules that did nothing:** reappraisal and family rejection acted on states recomputed every month; they now act on states that last.
- **Emigration:** an emigrant now takes on the new country's acceptance, law, stigma and hardship rates.
- **Early education** acts once school has started.
- **Attachment** is near Hazan & Shaver's 56/25/19.
- **Transitions:** steps no longer block each other; women work abroad from Manila and Jakarta; women are called up in the Nordics; smoking differs by sex.
- **Identity by generation:** his generation now decides whether he names his identity (North American lives at 30: 0.4% born 1950, 18.7% born 2010).
- **Friendships:** he makes friends as an adult and they deepen, about 1–1.4 close and 5 in all; before, under one close friend.

## Talking to him, and the parts talking to each other

- **Speed:** a key/value cache in generation; a chat reply on the processor dropped from 5.5 s to 0.8 s, with the same output.
- **Chat:**
  - errors reach the page; replies end at the next speaker
  - a live life and a woken checkpoint share the same "on his mind", including his psyche
- **Wiring tests** check that identity, prejudice, groups and society agree over whole lives, including after emigration, and that the pages read only fields that are sent.

## Getting ready to publish

- **Five Haiku research audits,** verified, gave the checklist in `PUBLISHING.md`. The decisions still open are:
  - the licence
  - the personal email in git history
  - Gallup and WHO reuse
  - the judgement-heavy society labels
- **Done:**
  - content notes (README, life page, chat)
  - licences and attribution
  - `ODD.md`, `MODEL_CARD.md`, `DATASHEET.md`, `VALIDATION.md`
  - `CITATION.cff`, `CONTRIBUTING.md`, `SECURITY.md`
  - pinned dependencies
  - the README brought up to date, and these logs moved here

---

## More on him, after the publishing work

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
- **The hybrid objective** (round 3 A2): GPT-BERT's masked next-byte prediction, off by default (`hybrid_masked_share`).
- **Talking practice** (round 3 A3): graded conversations, checked for person, feeling and reason, off by default (`talk_practice`).
- **Poverty passing down** (C2, held-out income rank slope), **a housing ladder** (rent, buy, evicted, repossessed) and **a workplace** (a boss and colleagues).
- **The life page** shows his boss, colleagues and home; **a BLiMP scorer** (`tools/blimp.py`) tests his grammar on
  minimal pairs you supply.
- **Grandparenting as a role**, and **four parts that listened for event keys nobody emits**, now fixed: generativity, identity status, the abandonment schema, and beliefs and grudges after hardships.

---

**Next:** run the population check in the order of `RUNBOOK.md`. Until then, every rate quoted for rounds 9 onward
comes from a small diagnostic, not the full check.
