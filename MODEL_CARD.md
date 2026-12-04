# Model card: the network a Vega life raises

After Mitchell et al. 2019, *Model Cards for Model Reporting* (https://arxiv.org/abs/1810.03993). The sections below
follow theirs. The simulator that supplies the model's experience is described in `ODD.md`. Its training text is
described in `DATASHEET.md`.

## Model details

- **Type:** a byte-level, decoder-only transformer (`vegalife/model.py`):
  - 259 tokens (256 bytes plus 3 specials)
  - rotary positions, RMSNorm, a GELU feed-forward
  - a 512-byte context
- **Size:** grows with age (`growth.py`), from about 0.5M parameters at birth:
  - width final by 6 (~386M on the full profile)
  - one association layer a year to 18 (~848M)
  - executive layers to ~1.0B at 30

  Growth preserves function; layers have critical periods, then harden. The `laptop` profile stops at ~158M, `tiny` at ~3M.
- **Training:**
  - next-byte prediction on what he hears each month, with some replay of earlier months
  - reinforcement learning from verifiable rewards (GRPO, `rlvr.py`) on the problems and situations he meets
  - offline replay in sleep
- **Each run is one life:** a seed, its factors and its profile. There is no shared pretrained model; every life raises its own.
- **Licence and citation:** see `PUBLISHING.md` (licence not yet chosen) and `CITATION.cff`.

## Intended use

- **What it is for:** research on how circumstances, timing and experience shape what a small model learns and how it speaks:
  - developmental curves
  - what-if experiments in the arena
  - probes of what its hidden states carry
- **Out of scope:**
  - any inference about real people
  - a general chatbot or assistant
  - advice of any kind
  - a stand-in for clinical, demographic or social-science evidence

  The life is simulated, and the model speaks only as well as that life taught it.

## Factors

What changes what it learns:
- **Its circumstances** (88 factors: family, region, society, schooling, adversity, technology and others).
- **The seed.**
- **The profile:** size and optimiser.
- **Interventions** made during the life.

Ablations (`arena.py`) switch parts of the mind off.

## Metrics

- **Loss on held-out speech:** recorded as the state "language".
- **Problem solving:** the success rate on verifiable problems.
- **Cognition:** loss after neurodegeneration damage, in late life.
- **Probes:** linear (ridge) probes of the hidden state for:
  - his mood and worry (self-knowledge)
  - his schemas
  - his age
  - his meaning, esteem and life satisfaction

  All are scored as R² on the most recent months, which were held out (`cortex.Probe`).
- **Speech and recall** (round 83):
  - speech measures: type-token ratio, word length, sentence length
  - recall of his own past, against what happened (rounds 84-85)
  - repeat agreement on the schema items (round 43)

## Evaluation data

- Held-out speech from his own life.
- Problems with known answers.
- The simulator's own record, used as ground truth for the probes and for his answers (`tools/psyche_score.py`).

No standard benchmark has yet been run. A BLiMP evaluation at ages 6, 12, 18 and 30 is planned (round 7) but not done.

## Training data

He hears simulated speech, events and thoughts from his own life (see `DATASHEET.md`). Optional reading files can be
added from school age.

## Quantitative analyses

None to report yet for the current code. Round 3's laptop-sized lives ran before rounds 9-100. Since then:
- **No life has run on the current code past 18.** So the dictionary, probes, speech and recall measures have not produced results yet.
- **Their tools are tested only on synthetic data.**

Results will go here once a life has run, split by the factors above and across at least three seeds (round 7.4).

## Ethical considerations

- **Sensitive topics in the training text:**
  - suicide, self-harm, abuse, violence, prejudice
  - sexual orientation and gender identity
  - caste, religion, child marriage

  These are described factually and without methods (see the README's content note). Some society levels and group costs are judgement, not data (`tools/ledger.py`). They should not be read as claims about real places or peoples.
- **What it is not:** the model speaks as a simulated person. Its words are not testimony about real lives.
- **Mixed sources:** calibration figures come from published sources (`bibliography.md`), some with reuse terms of their own.

## Caveats and recommendations

- **Not yet checked:** every change since `6d024a8` is built but not run (`RUNBOOK.md`). Check the population report before relying on any rate.
- **Small model:** generation is byte by byte from a small model. Expect broken or odd text, especially early in life.
- **One life per run:** results from one life are anecdotes. Use several seeds, and the population tools, for claims.
