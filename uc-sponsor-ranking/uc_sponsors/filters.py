"""FILTERS: which trials are allowed into the ranking.

HOW TO ADD A NEW FILTER (one small function):

    @trial_filter
    def only_adults_trials(t, cfg):
        \"\"\"Keep only trials with at least 50 patients.\"\"\"
        return t.enrollment >= 50

Return True to KEEP the trial, False to drop it. The first line of the docstring is
shown in the results report. A filter needing a setting reads it from `cfg`
(add the setting to Config in config.py and, if you like, a flag in main.py).
"""
import re
from collections import Counter
from typing import List, Tuple

from .config import Config
from .models import Trial

FILTERS = []  # filled in by the @trial_filter decorator, in the order defined below


def trial_filter(fn):
    FILTERS.append(fn)
    return fn


UC_RE = re.compile(r"ulcerative colitis|colitis,? ulcerative", re.I)


@trial_filter
def has_sponsor(t: Trial, cfg: Config) -> bool:
    """Trial has a named lead sponsor."""
    return bool(t.sponsor)


@trial_filter
def is_phase_2(t: Trial, cfg: Config) -> bool:
    """Phase includes Phase 2 (so Phase 1/2 and Phase 2/3 count)."""
    return "PHASE2" in t.phases


@trial_filter
def is_ulcerative_colitis(t: Trial, cfg: Config) -> bool:
    """Ulcerative colitis is a listed condition or is named in the title."""
    return any(UC_RE.search(c) for c in t.conditions) or bool(UC_RE.search(t.title))


@trial_filter
def industry_sponsor_only(t: Trial, cfg: Config) -> bool:
    """Lead sponsor is a company (funder type INDUSTRY), the buyers BF Labs targets."""
    return (not cfg.industry_only) or t.sponsor_class == "INDUSTRY"


@trial_filter
def minimum_enrollment(t: Trial, cfg: Config) -> bool:
    """Trial enrols at least --min-enrollment patients (off by default)."""
    return t.enrollment >= cfg.min_enrollment


@trial_filter
def started_after_year(t: Trial, cfg: Config) -> bool:
    """Trial started in or after --start-after year (off by default)."""
    if cfg.start_after_year is None:
        return True
    return t.start is not None and t.start.year >= cfg.start_after_year


def apply_filters(trials: List[Trial], cfg: Config) -> Tuple[List[Trial], list]:
    """Return (kept trials, funnel). The funnel records how many each filter dropped,
    so you can always explain why a trial is missing."""
    seen, unique = set(), []
    for t in trials:                      # drop duplicate NCT ids (e.g. repeated pages)
        if t.nct not in seen:
            seen.add(t.nct)
            unique.append(t)

    funnel = [("Records read", len(trials), 0)]
    if len(unique) != len(trials):
        funnel.append(("Duplicate records removed", len(unique), len(trials) - len(unique)))
    kept = unique
    for f in FILTERS:
        before = len(kept)
        kept = [t for t in kept if f(t, cfg)]
        desc = (f.__doc__ or f.__name__).strip().splitlines()[0]
        funnel.append((desc, len(kept), before - len(kept)))
    return kept, funnel
