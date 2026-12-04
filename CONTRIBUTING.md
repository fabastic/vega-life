# Contributing

## Running it

```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt   # torch: pick the build for your GPU from pytorch.org
.venv\Scripts\python -m pytest -q               # about 20-45 minutes on a CPU
python tools/population.py 400                  # the population check, no GPU needed
```

## The rules the code keeps

- **Every number names its source or says it is judgement.**
  - Check a figure on its source page before using it, and cite it in the comment and in `bibliography.md`, with its licence.
  - A value with no checked source is labelled `judgement`, and `tools/ledger.py` will list it.
- **Tuned and held out stay apart.** A rate used to set a rule goes in `TARGETS`. A rate never used goes in `HELDOUT` (`tools/population.py`). When a fix uses a held-out rate, move it to `TARGETS` and add a new held-out one.
- **Each module has its own random generator.** Adding a draw to one module must not shift the draws of another.
- **States recomputed every month** (mood, felt loneliness, sleep) cannot be pushed directly. Act on the states they are built from.
- **A change is built until it is run.** Record new work as "built, not run" until the population check has run on it. Say which commit a result was measured on.
- **One change per commit,** so a population run can trace which commit moved which rate.

## Sensitive content

The simulated lives include suicide, self-harm, abuse, prejudice and other hard things:
- Describe them factually, never with methods.
- Model group costs as structural, scaled by society, never as traits of a people.
- Mark judgement about real places as judgement.
