"""SCORING RULES: how many points each trial earns, and why.

Each rule looks at ONE trial and returns a list of awards: (points, label).
The label is what appears in the results ("+3 Live trial"), so the final score is
always fully explained by the awards that add up to it.

HOW TO ADD A NEW SCORING RULE (one small function):

    @scoring_rule
    def phase_2_3_bonus(t, cfg):
        \"\"\"Bonus for Phase 2/3 trials (closer to approval).\"\"\"
        if "PHASE3" in t.phases:
            return [(cfg.weights["phase_2_3"], "Phase 2/3 trial")]
        return []

Then add `"phase_2_3": 1.0` to DEFAULT_WEIGHTS in config.py. That is all: it is
scored, summed, explained and written to the result files automatically.
"""
from typing import List, Tuple

from .config import ACTIVE_STATUSES, DEAD_STATUSES, Config
from .models import Trial

Award = Tuple[float, str]
RULES = []  # filled in by @scoring_rule


def scoring_rule(fn):
    RULES.append(fn)
    return fn


# Labels are constants so reports group identical awards together.
LABEL_LIVE = "Live trial"
LABEL_OTHER = "Completed / other status"
LABEL_DEAD = "Stopped trial (terminated/withdrawn/suspended)"
LABEL_RECENT = "Started in last {n} years"
LABEL_LARGE = "Large trial (>= {n} patients)"


def is_recent(t: Trial, cfg: Config) -> bool:
    return bool(t.start) and (cfg.as_of - t.start).days <= cfg.recent_years * 365.25


@scoring_rule
def status_points(t: Trial, cfg: Config) -> List[Award]:
    """Points for the trial's status: live > completed > stopped."""
    w = cfg.weights
    if t.status in ACTIVE_STATUSES:
        return [(w["live_trial"], LABEL_LIVE)]
    if t.status in DEAD_STATUSES:
        return [(w["dead_trial"], LABEL_DEAD)]
    return [(w["other_status"], LABEL_OTHER)]


@scoring_rule
def recent_start_bonus(t: Trial, cfg: Config) -> List[Award]:
    """Bonus if the trial started recently. Stopped trials get nothing."""
    if t.status not in DEAD_STATUSES and is_recent(t, cfg):
        return [(cfg.weights["recent_start"], LABEL_RECENT.format(n=cfg.recent_years))]
    return []


@scoring_rule
def large_trial_bonus(t: Trial, cfg: Config) -> List[Award]:
    """Bonus for big trials. Weight is 0 by default; raise it in config.py to switch on."""
    if cfg.weights["large_trial"] and t.enrollment >= cfg.large_trial_min \
            and t.status not in DEAD_STATUSES:
        return [(cfg.weights["large_trial"], LABEL_LARGE.format(n=cfg.large_trial_min))]
    return []


def score_trial(t: Trial, cfg: Config) -> List[Award]:
    awards = []
    for rule in RULES:
        awards.extend(rule(t, cfg))
    return awards
