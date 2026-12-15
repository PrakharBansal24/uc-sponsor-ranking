#!/usr/bin/env python3
"""Rank sponsors of Phase 2 ulcerative colitis trials from ClinicalTrials.gov.

    python main.py                                   # live API (the assignment's main path)
    python main.py --input-csv data/ctg-studies-export.csv   # offline, from a website export
    python main.py --min-enrollment 100 --start-after 2022   # extra filters
    python main.py --weight live_trial=5 --weight recent_start=2
    python main.py --merge-parents                   # group subsidiaries under parents

Results are written to results/ (sponsor_ranking.csv, trial_scores.csv, sponsor_ranking.md).
Standard library only.
"""
import argparse
from datetime import date

from uc_sponsors import data
from uc_sponsors.config import Config
from uc_sponsors.filters import apply_filters
from uc_sponsors.ranking import rank_sponsors
from uc_sponsors.report import print_summary, write_all


def build_config(args) -> Config:
    cfg = Config(
        as_of=date.fromisoformat(args.as_of) if args.as_of else date.today(),
        industry_only=not args.include_non_industry,
        min_enrollment=args.min_enrollment,
        start_after_year=args.start_after,
        merge_parents=args.merge_parents,
        top_n=args.top,
        out_dir=args.out_dir,
    )
    for item in args.weight:                       # --weight name=value
        name, _, value = item.partition("=")
        if name not in cfg.weights:
            raise SystemExit(f"Unknown weight '{name}'. Choices: {', '.join(cfg.weights)}")
        cfg.weights[name] = float(value)
    return cfg


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    src = ap.add_argument_group("data source (default: live ClinicalTrials.gov API)")
    src.add_argument("--input-csv", help="a ClinicalTrials.gov CSV export")
    src.add_argument("--input-json", help="a saved API response, for offline tests")
    f = ap.add_argument_group("filters")
    f.add_argument("--include-non-industry", action="store_true",
                   help="also rank universities, NIH and other non-company sponsors")
    f.add_argument("--min-enrollment", type=int, default=0, help="drop trials smaller than this")
    f.add_argument("--start-after", type=int, help="drop trials that started before this year")
    r = ap.add_argument_group("ranking")
    r.add_argument("--weight", action="append", default=[], metavar="NAME=VALUE",
                   help="override a scoring weight; repeatable")
    r.add_argument("--merge-parents", action="store_true",
                   help="group subsidiaries under their parent company")
    r.add_argument("--as-of", help="YYYY-MM-DD used for 'recent' (default: today)")
    o = ap.add_argument_group("output")
    o.add_argument("--top", type=int, default=20)
    o.add_argument("--out-dir", default="results")
    args = ap.parse_args()

    cfg = build_config(args)
    if args.input_csv:
        trials, source = data.load_csv(args.input_csv), f"CSV export {args.input_csv}"
    elif args.input_json:
        trials, source = data.load_api_json(args.input_json), f"saved API JSON {args.input_json}"
    else:
        trials, source = data.fetch_api_trials(), "ClinicalTrials.gov API v2 (live)"

    kept, funnel = apply_filters(trials, cfg)
    results = rank_sponsors(kept, cfg)
    paths = write_all(results, funnel, cfg, source)
    print_summary(results, funnel, cfg, paths)


if __name__ == "__main__":
    main()
