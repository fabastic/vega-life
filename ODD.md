# Vega Life: model description in the ODD format

Following the ODD protocol, second update (Grimm et al. 2020, *JASSS* 23(2):7, https://www.jasss.org/23/2/7.html). The
description is of the simulator in `vegalife/` at round 100 (2026-12-04). It describes what the code does; where a rule
is judgement, not data, the code says so and `tools/ledger.py` lists it. The language model that the simulation
raises is described in `MODEL_CARD.md`.

## 1. Purpose and patterns

**Purpose.** The simulator lives one person's life, month by month from birth, so that:
1. a small language model can be raised on the language of that life (`trainer.py`)
2. what-if experiments can ask how circumstances shape a life (the arena)

It is a life-course microsimulation of one agent at a time, not a model of a population's interactions.

**Patterns used to judge it.** These are the rates in `tools/population.py`:
- **38 tuned targets:** life expectancy by sex and its gap; causes of death; marriage, affairs and separation; adverse childhood experiences and their link to depression; depression screening; money stress by age; frailty and care homes; smoking; a degree by 30; identity by generation; suicide; and others.
- **6 held-out targets:** never used to set any rule.
- **Two cross-society correlations:** wealth inequality against income Gini, and money strain against poverty.

Each target names its source. Results are reported with 95% bootstrap intervals.

## 2. Entities, state variables and scales

**Entities:**
- **The person** (`world.Person`). His state is a dictionary of 76 variables in seven groups (`world.GROUPS`): body 17, mind 18, social 10, economy 11, chemistry 8, drives 4, personality 8. Each module adds its own state.
- **His relatives** (`family.Relative`): parents, grandparents, siblings, partners, children, pets. Each has a relation, a birth month, closeness and vital status; partners also have sex, cohabitation and marriage.
- **His friends** (`people.Circle`), with closeness and kindness.
- **His society** (`society.Society`): one of 39 archetypes inside one of 11 regions, with levels for tightness, welfare, law, violence, faith, equality, exam pressure, arranged marriage, the legal status of same-sex relations and marriage, conscription, caste, monsoon, land and customs. Each archetype has a representative country with World Bank figures (`worlddata.py`).
- **His groups, identity and psyche** (`groups.py`, `identity.py`, `psyche.py`).

**Factors.** 88 factors (`factors.py`) describe his circumstances. Each is drawn from the run's seed and his family, set before birth, scheduled for an age, or changed live.

**Scales:**
- One step is one month, from birth until death or 105 years.
- Place is one of 11 regions and 39 societies; calendar time is the birth year (1950-2010) plus his age (`timeline.py`).

## 3. Process overview and scheduling

Each month runs `world.Person.step_month`. The person's character step follows it (`character.Character.step`), and in a trained life so does the learning step (`trainer.py`). The order:
1. Last month's ups and downs fade; consequences scheduled earlier arrive.
2. **The world acts**, in labelled blocks:
   - friends, caregiving and parenting
   - early-life exposures (antibiotics, pollution, methylation)
   - chronic stress, adolescence, the news, echo chambers, AI tools
   - school
   - early, middle and late adulthood: work and money
   - ageing and health
3. **Needs and urges** (`drives.py`), then other people's view of him (`tom.py`).
4. **Each module steps in turn**, and its events are recorded:
   - family, work, bonds, mental health
   - phone, prejudice, the seasons of life
   - illness, hormones, hardships, economy
   - surroundings, the world's calendar
   - society, identity, groups
5. Adverse childhood experiences are counted from this month's events.
6. The psyche learns from this month's events: schemas, coping, regulation.
7. **Body chemistry and the month's best moment.**
8. **Mortality.** A Gompertz hazard (doubling about every 8 years of adult age) is scaled by:
   - health, care, unemployment, pollution, widowhood, work hours and mental health
   - named diseases
   - sex and the society's country (rounds 9.6, 14, 22, 26)
   - an added risk of death in early childhood

   A named cause is given to every death.
9. Age moves on one month.

Every module has its own random generator, so adding one module does not shift the random draws of the others.

## 4. Design concepts

- **Basic principles.** These are taken from published work and named in each module's docstring. Examples:
  - adverse childhood experiences (Felitti et al. 1998)
  - minority stress (Meyer 2003)
  - schema therapy (Young et al. 2003)
  - coping (Lazarus & Folkman 1984)
  - Gompertz mortality
- **Emergence.** Lifespan, the causes of death, marriage and separation, depression and the age curves of mood and loneliness all emerge from the monthly rules; none is set directly.
- **Adaptation.** He adapts in several ways: coping and emotion regulation are learned from what worked, by a delta rule; schemas form from events; bonds change pattern under conflict; in a trained life, choices come from the network.
- **Objectives.** In a trained life he learns to choose, rewarded by verifiable outcomes (`trainer.py`). Without the network, choices are random.
- **Learning.** The language model learns from what he hears (see `MODEL_CARD.md`). In the simulator, learning means the psyche's value updates and schema formation.
- **Prediction.** Not modelled: he does not forecast.
- **Sensing.** He reacts to his own state and to events in his life, not to other agents' internal states. Others' views of him are modelled (`tom.py`).
- **Interaction.** Interaction is with simulated relatives, friends and institutions, not with other full agents.
- **Stochasticity.** All events are drawn from monthly or yearly hazards. Seeds make every life reproducible.
- **Collectives.** Families, groups (caste, faith, migrant status and others) and societies.
- **Observation.** Observed through the happenings log, the yearly samples in `tools/population.py`, the trainer's status file, and the arena's measures.

## 5. Initialisation

At birth:
- **Factors** are drawn from the seed: sex, family status, region and many more (`factors.sample`).
- **Family:** parents, grandparents and siblings are seeded.
- **Society and groups:** a society is drawn within the region; caste and faith-minority membership are drawn.
- **Identity:** the orientation and gender-identity dispositions are drawn.
- **Genome and traits:** the genome sets height and temperament.
- **The psyche** starts with weak schemas.

A life resumed from older code keeps what was already drawn and lived (`world.upgrade`, `identity.adopt`).

## 6. Input data

There are no time-series inputs. Fixed published figures set rates and targets. Each is named in the code, and those
used are listed in `bibliography.md`, with licences and attribution. The country figures are World Bank WDI, read
through the API on 2026-12-04, in `worlddata.py` and `society.COUNTRY`.

## 7. Submodels

Each module documents its own submodel in its docstring, with sources and the values that are judgement:
- `family.py`, `bonds.py`, `people.py`: family, relationships, friends
- `schooling.py`, `career.py`, `economy.py`: school, university, work, money, migration
- `illness.py`, `hormones.py`, `mental.py`: diseases, body, mental health
- `hardships.py`: substances, accidents, crime, debt, war, faith, suicide
- `seasons.py`: the moments of each age; care homes and living with family
- `society.py`, `worlddata.py`, `groups.py`, `identity.py`, `prejudice.py`: society, data, groups, identity, prejudice
- `psyche.py`: schemas, coping, regulation, identity status, attachment, meaning, resilience
- `ace.py`, `timeline.py`, `surroundings.py`, `digital.py`, `drives.py`, `tom.py`: adversity, history, place, phone, drives, other minds

Rationale and validation for each round are in `docs/history/round*.md`. What has not yet been run is in `RUNBOOK.md`, and what
is left before publishing is in `PUBLISHING.md`.
