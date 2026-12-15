"""Writes the result files and the console summary. Nothing here decides scores."""
import csv
import os
from typing import List

from .config import WEIGHT_DESCRIPTIONS, Config
from .filters import FILTERS
from .ranking import SponsorResult
from .scoring import RULES


def write_all(results: List[SponsorResult], funnel: list, cfg: Config, source: str):
    os.makedirs(cfg.out_dir, exist_ok=True)
    paths = {
        "ranking": os.path.join(cfg.out_dir, "sponsor_ranking.csv"),
        "trials": os.path.join(cfg.out_dir, "trial_scores.csv"),
        "report": os.path.join(cfg.out_dir, "sponsor_ranking.md"),
    }
    _write_ranking_csv(paths["ranking"], results)
    _write_trials_csv(paths["trials"], results)
    _write_markdown(paths["report"], results, funnel, cfg, source)
    return paths


def _write_ranking_csv(path, results):
    cols = ["rank", "sponsor", "score", "reason", "points_breakdown", "trials",
            "active_trials", "recent_trials", "stopped_trials", "total_enrollment"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in results:
            w.writerow([r.rank, r.name, f"{r.score:g}", r.reason, r.breakdown_text,
                        len(r.trials), r.n_active, r.n_recent, r.n_stopped, r.enrollment])


def _write_trials_csv(path, results):
    """One row per trial: the audit trail behind every sponsor score."""
    cols = ["sponsor_rank", "sponsor", "nct_id", "title", "status", "start_date",
            "enrollment", "points", "how_points_were_earned"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in results:
            for ts in sorted(r.trials, key=lambda s: (-s.points, s.trial.nct)):
                t = ts.trial
                w.writerow([r.rank, r.name, t.nct, t.title, t.status,
                            t.start or "", t.enrollment, f"{ts.points:g}", ts.explanation])


def _write_markdown(path, results, funnel, cfg, source):
    L = [f"# Phase 2 ulcerative colitis: sponsor ranking",
         "",
         f"Source: {source}  |  As of: {cfg.as_of}  |  Sponsors ranked: {len(results)}",
         "",
         "## How the score works",
         "",
         "A sponsor's score is the sum of the points its trials earn.",
         "",
         "| Rule | Points |", "|---|---|"]
    for key, desc in WEIGHT_DESCRIPTIONS.items():
        L.append(f"| {desc.format(recent_years=cfg.recent_years, large_trial_min=cfg.large_trial_min)}"
                 f" | {cfg.weights[key]:+g} |")
    L += ["", "Ties are broken by: more live trials, then more enrolled patients, then name.",
          "", "## Which trials were included", "", "| Step | Dropped | Remaining |", "|---|---|---|"]
    for desc, remaining, dropped in funnel:
        L.append(f"| {desc} | {dropped} | {remaining} |")
    L += ["", f"## Top {min(cfg.top_n, len(results))} sponsors", ""]
    for r in results[:cfg.top_n]:
        L += [f"### {r.rank}. {r.name}: score {r.score:g}", "",
              f"**Reason:** {r.reason}", "",
              "| Points | Count | Subtotal |", "|---|---|---|"]
        for label, (count, pts) in r.breakdown.items():
            each = pts / count if count else 0
            L.append(f"| {label} ({each:+g} each) | {count} | {pts:+g} |")
        L += [f"| **Total** | {len(r.trials)} trials | **{r.score:g}** |", ""]
    L += ["Full list: `sponsor_ranking.csv`. Per-trial points: `trial_scores.csv`.", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def print_summary(results, funnel, cfg, paths):
    print("\nWhich trials were included:")
    for desc, remaining, dropped in funnel:
        print(f"  {desc:<82} dropped {dropped:>4}  remaining {remaining:>4}")
    print(f"\n{len(results)} sponsors ranked. Top {min(cfg.top_n, len(results))}:\n")
    for r in results[:cfg.top_n]:
        print(f"{r.rank:>2}. {r.name}  (score {r.score:g})")
        print(f"    reason:  {r.reason}")
        print(f"    points:  {r.breakdown_text}")
    print("\nWrote:")
    for p in paths.values():
        print(f"  {p}")
