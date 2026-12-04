# Before publishing Vega Life

Compiled 2026-12-04 from five read-only audits:
- repo hygiene
- sensitive content
- data licences
- publishing standards
- claims in the docs

Each finding below was checked against the files or source pages. Findings that turned out wrong or already handled are
listed at the end. Items marked **decision** need the owner's call; the rest are work.

## 1. Blockers

| # | What | Why | Status |
|---|---|---|---|
| 1 | **Add a LICENSE.** | Without one, nobody may legally reuse the code. **Decision:** which licence. MIT or Apache-2.0 are the usual for research code. | open |
| 2 | **Personal email in git history.** All commits carry the author's personal address. | It becomes public with the repo. **Decision:** keep it, or rewrite history with a mailmap and `git filter-repo` before going public. The rewrite is irreversible and needs a force-push. | open |
| 3 | **Content note.** The README and the pages that show event text need a short note before the content. | The life includes suicide, self-harm, sexual abuse, overdose, violence, prejudice, child marriage and child labour. The texts are factual and never describe a suicide or self-harm method, but nothing warned readers. | **done**: README, the life page and the chat now carry a note |
| 4 | **Run the population check before publishing any results.** | Rounds 9–100 are built but not run (`RUNBOOK.md`). Publishing now means publishing the code, not results. | open |
| 5 | **Gallup figures.** | Gallup's terms bar "copying, redistribution, retransmission, publication" without permission, and any web reference must "provide a link back to the original content" (gallup.com/Terms, checked 2026-12-04). The figures are cited, not copied, but the terms do not say a statistic may be quoted. **Decision:** link back and cite, or ask Gallup Permissions. | open |

## 2. Should fix

| # | What | Status |
|---|---|---|
| 6 | **World Bank attribution.** Use the required format: "The World Bank: World Development Indicators: <data source>". The default licence is CC BY 4.0. Some series come from third parties, named in each indicator's metadata: homicide from UNODC; alcohol and suicide from WHO; life expectancy from UN WPP and national offices. WHO material is CC BY-NC-SA 3.0 IGO (non-commercial, share-alike). **Decision:** whether that matters for your use. | attribution **done** (`bibliography.md`, `worlddata.py`); the WHO question is open |
| 7 | **Bibliography.** Add a licence or status, a URL and an access date to every source. Specifically: CDC (public domain; credit the agency); NIDCR (its requested credit line); Pew (its citation template); Rein 2022 (DOI and the AMA copyright line); Hughes 2008 (PMCID and note that the PMC copy is an author manuscript); Williams Institute (authors, date, URL). | **done** (Licences and attribution, in `bibliography.md`); per-indicator WDI metadata beyond 4 series is not checked |
| 8 | **README.** It does not describe rounds 9–100: societies, identity, groups, psyche, the feature dictionary, world data, the arena experiments and the new tools. | **done** |
| 9 | **Pin dependencies.** `requirements.txt` has only `torch>=2.6` and `pytest`. Pin the versions used, or add a `pyproject.toml`. | **done** (pinned) |
| 10 | **Add a `CITATION.cff`.** Schema 1.2.0 requires `cff-version`, `message`, `title` and `authors`. Add `version`, `date-released`, `license` and `repository-code`. | **done**, except `license`, which waits on item 1 |
| 11 | **Model description to standard.** An ODD description (Grimm et al. 2020): purpose and patterns, entities, process and scheduling, design concepts, initialisation, input data, submodels. A model card for the language model (Mitchell et al. 2019). A datasheet for the simulated text corpus (Gebru et al.). | **done**: `ODD.md`, `MODEL_CARD.md`, `DATASHEET.md` |
| 12 | **Validation report in ISPOR-SMDM terms (Eddy et al. 2012).** Face validity (who reviewed it), internal (tests), cross (other models), external (the held-out targets only, since calibration targets do not count) and predictive (none yet, say so). The sensitivity sweep is reported apart. | **done**: `VALIDATION.md`; results wait on the runs |
| 13 | **Sensitive-content judgement calls.** "Kin duty" ("black tax") applies only to African societies; neighbourhood societies (favela, township, inner city) carry a violence bump; the birth-order figure for orientation is unchecked. All are labelled judgement in the code but not on the pages. **Decision:** keep and label, widen, or drop. | open |
| 14 | **Stale doc numbers.** The README says 16 population rates where there are now over 30. It points to `targets_heldout.py` and `experiment_runner.py`, which do not exist under those names. The README profile table disagrees with `growth.py`. | **done** for the count and the references; the profile table was checked and matches `growth.py` (cap 220M, stops at ~158M) |

## 3. Nice to have

- ~~Move the round logs (`docs/history/round*.md`, including `docs/history/round4.md` with spaces in its name) into `docs/history/` and update the links.~~ Done: `docs/history/`.
- ~~Add `*.log` to `.gitignore`.~~ Done.
- ~~Add `CONTRIBUTING.md` and `SECURITY.md`.~~ Done.
- Check the STRESS-ABS checklist (Monks et al. 2019). Its paper could not be opened, so its items are unverified.
- Reword the moralising cannabis line ("losing whole months to it").

## 4. Done during this check (2026-12-04)

- **Personal path:** the Windows path with the owner's name is out of the README. No tracked file now contains it.
- **Old calibration results:** the README and CALIBRATION.md now date them (2026-10-30) and say they predate rounds 9–100.
- **The round 100 audit:** it no longer says "checked against data" for parts whose inputs were read but whose outcomes were never run.
- **Labels:** superseded and diagnostic-only numbers are now marked as such (the sex hazard ratio, the 11.2% smoking figure).
- **Identity by generation:** a bug let older generations catch up with the young in naming their identity. Fixed; North American lives at 30 now show 0.4% for those born in 1950 and 18.7% for those born in 2010.

## 5. Audit findings that were wrong or already handled

- **"No child labour or child marriage text":** both are in `society._customs`.
- **"Favela violence 0.85":** that is the archetype literal. Violence is set at load from World Bank homicide data, plus a labelled neighbourhood bump.
- **"Two orientation draws":** the draw in `prejudice.py` is kept on purpose so its later random draws do not shift. `identity.py` owns the value.
- **"The folder is not a git repository":** it is, with a remote on GitHub.
- **Secrets:** none found in tracked files.
- **`runs/`:** it is not tracked, and no checkpoints are committed.
