# Phase 2 ulcerative colitis: sponsor ranking

Pulls Phase 2 ulcerative colitis (UC) trials from the ClinicalTrials.gov v2 API and ranks the
sponsors by how likely they are to be running a live, relevant programme right now. Every score
comes with a plain-English reason and a line-by-line points breakdown.

Standard library only (Python 3.8+).

## Run it

```bash
python main.py                                          # live API (main path)
python main.py --input-csv data/ctg-studies-export.csv  # offline, from a website CSV export
python tests/test_ranking.py                            # tests
```

Useful options: `--top 30`, `--include-non-industry`, `--min-enrollment 100`, `--start-after 2022`,
`--weight live_trial=5`, `--merge-parents`, `--as-of 2026-12-15`.

## Results (written to `results/`)

| File | What it holds |
|---|---|
| `sponsor_ranking.csv` | One row per sponsor: rank, score, **reason**, **points_breakdown**, counts |
| `trial_scores.csv` | One row per trial: points earned and why (the audit trail behind every score) |
| `sponsor_ranking.md` | Readable report: scoring table, which trials were included, top sponsors with breakdown tables |

## How the score works

Each trial earns points; a sponsor's score is the sum over its trials.

| Rule | Points |
|---|---|
| Live trial (recruiting, active not recruiting, not yet recruiting, enrolling by invitation) | +3 |
| Completed or other status | +1 |
| Stopped trial (terminated, withdrawn, suspended) | +0 |
| Started in the last 3 years (not for stopped trials) | +1 |

Example, Eli Lilly = **18**: 4 live trials (4 x +3 = 12) + 4 started in the last 3 years
(4 x +1 = 4) + 2 completed trials (2 x +1 = 2).

Ties break on: more live trials, then more enrolled patients, then name.

**Why:** the aim is to find biotech/pharma teams running trials now. Live and recent trials count
most, stopped programmes count for nothing, and only company sponsors (funder type `INDUSTRY`)
are ranked by default because universities and NIH are not the buyers.

## Which trials are included

A trial is kept if it has a lead sponsor, its phases include Phase 2 (so Phase 1/2 and Phase 2/3
count), ulcerative colitis is a listed condition or is named in the title, and the sponsor is a
company. `sponsor_ranking.md` shows how many trials each step dropped.

## Project layout

```
main.py                  command-line entry point
uc_sponsors/config.py    weights, statuses, settings   <- change numbers here
uc_sponsors/filters.py   which trials count            <- add filters here
uc_sponsors/scoring.py   how trials earn points        <- add scoring rules here
uc_sponsors/ranking.py   groups by sponsor, sorts, writes reasons
uc_sponsors/data.py      API / CSV / JSON loaders
uc_sponsors/report.py    writes the result files
tests/                   tests and a small synthetic fixture
data/                    CSV export of the registry (for offline runs)
```

## How to change things (each is a small, isolated edit)

**Change a weight:** edit `DEFAULT_WEIGHTS` in `config.py`, or run `--weight live_trial=5`.

**Add a filter** (`filters.py`): add one function; it runs automatically and appears in the report.

```python
@trial_filter
def adults_only_large(t, cfg):
    """Trial enrols at least 50 patients."""
    return t.enrollment >= 50
```

**Add a scoring rule** (`scoring.py`): add one function, plus its weight in `config.py`.

```python
@scoring_rule
def phase_2_3_bonus(t, cfg):
    """Bonus for Phase 2/3 trials."""
    return [(cfg.weights["phase_2_3"], "Phase 2/3 trial")] if "PHASE3" in t.phases else []
```

**Change the tie-break:** edit the `results.sort(...)` line in `ranking.py`.

**Group subsidiaries under parents:** run `--merge-parents`, and edit `PARENT_COMPANIES` in `config.py`.

**Use another data source:** write a loader in `data.py` that returns a list of `Trial` objects.

## Known limitations

- Sponsor names are lightly normalised (case, "Inc.", "Ltd"). Subsidiaries are only grouped with `--merge-parents`.
- Trial count favours large pharma; it says nothing about company size or fit.
- Registry dates are sometimes missing, so those trials get no recency bonus.
- A UC trial registered only under a general IBD term with no UC in its title is excluded.
- `tests/fixture.json` is synthetic data used only to test the logic.
