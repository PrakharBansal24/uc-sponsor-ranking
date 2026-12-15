"""All the numbers and switches you are likely to want to change live in this file.

Change a weight here (or with --weight name=value on the command line) and the whole
pipeline, the result files and the explanations all follow automatically.
"""
from dataclasses import dataclass, field
from datetime import date
from typing import Dict, Optional

# Statuses that mean the trial is running or about to run.
ACTIVE_STATUSES = {"RECRUITING", "ACTIVE_NOT_RECRUITING", "NOT_YET_RECRUITING",
                   "ENROLLING_BY_INVITATION"}
# Statuses that say nothing good about current activity.
DEAD_STATUSES = {"TERMINATED", "WITHDRAWN", "SUSPENDED"}

# Points per rule. The keys are used by the scoring rules in scoring.py.
DEFAULT_WEIGHTS = {
    "live_trial": 3.0,     # trial is recruiting / active / about to start
    "other_status": 1.0,   # completed, unknown, etc.
    "dead_trial": 0.0,     # terminated, withdrawn, suspended
    "recent_start": 1.0,   # started within `recent_years` (not for dead trials)
    "large_trial": 0.0,    # OFF by default: bonus for trials with many patients
}

# Plain-English meaning of each weight, shown in the results report.
WEIGHT_DESCRIPTIONS = {
    "live_trial": "Live trial (recruiting, active not recruiting, not yet recruiting, enrolling by invitation)",
    "other_status": "Completed or other status",
    "dead_trial": "Stopped trial (terminated, withdrawn, suspended)",
    "recent_start": "Started in the last {recent_years} years (not for stopped trials)",
    "large_trial": "Large trial (at least {large_trial_min} patients)",
}

# Optional: treat subsidiaries as their parent. Used only with --merge-parents.
# Format: lower-case text found in the sponsor name -> name to group under.
# Check these before relying on them: ownership changes over time.
PARENT_COMPANIES = {
    "genentech": "Roche (incl. Genentech)",
    "hoffmann-la roche": "Roche (incl. Genentech)",
    "millennium pharmaceuticals": "Takeda (incl. Millennium)",
    "takeda": "Takeda (incl. Millennium)",
    "morphic therapeutic": "Eli Lilly and Company (incl. Morphic)",
    "eli lilly": "Eli Lilly and Company (incl. Morphic)",
    "prometheus biosciences": "Merck (incl. Prometheus)",
    "merck sharp & dohme": "Merck (incl. Prometheus)",
    "celgene": "Bristol-Myers Squibb (incl. Celgene)",
    "bristol-myers squibb": "Bristol-Myers Squibb (incl. Celgene)",
    "arena pharmaceuticals": "Pfizer (incl. Arena)",
}


@dataclass
class Config:
    as_of: date = field(default_factory=date.today)   # "today" for the recency rule
    recent_years: int = 3
    large_trial_min: int = 300
    weights: Dict[str, float] = field(default_factory=lambda: dict(DEFAULT_WEIGHTS))

    # Filter settings (each is used by a function in filters.py)
    industry_only: bool = True
    min_enrollment: int = 0
    start_after_year: Optional[int] = None
    merge_parents: bool = False

    # Output
    top_n: int = 20
    out_dir: str = "results"
