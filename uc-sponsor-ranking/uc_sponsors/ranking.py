"""Turns scored trials into a ranked list of sponsors, with explanations."""
import re
from collections import Counter, OrderedDict, defaultdict
from dataclasses import dataclass, field
from typing import Dict, List

from .config import ACTIVE_STATUSES, DEAD_STATUSES, PARENT_COMPANIES, Config
from .models import Trial
from .scoring import is_recent, score_trial

_SUFFIX = re.compile(
    r"[,.]?\s+(inc|incorporated|ltd|limited|llc|corp|corporation|co|company|plc|"
    r"gmbh|ag|sa|nv|bv|kg|kgaa|pty|pharmaceuticals?|pharma)\.?$", re.I)


def sponsor_key(name: str) -> str:
    """'Pfizer' and 'Pfizer Inc.' group together. Conservative on purpose."""
    k, prev = name.strip().lower(), None
    while prev != k:
        prev, k = k, _SUFFIX.sub("", k)
    return re.sub(r"[^a-z0-9]+", " ", k).strip()


def group_name(name: str, cfg: Config):
    """Return (grouping key, forced display name or None)."""
    if cfg.merge_parents:
        low = name.lower()
        for needle, parent in PARENT_COMPANIES.items():
            if needle in low:
                return parent.lower(), parent
    return sponsor_key(name), None


@dataclass
class TrialScore:
    trial: Trial
    awards: list                      # [(points, label), ...]

    @property
    def points(self) -> float:
        return sum(p for p, _ in self.awards)

    @property
    def explanation(self) -> str:
        return ", ".join(f"{p:+g} {label}" for p, label in self.awards)


@dataclass
class SponsorResult:
    name: str
    trials: List[TrialScore]
    rank: int = 0
    breakdown: Dict[str, list] = field(default_factory=OrderedDict)  # label -> [count, points]
    n_active: int = 0
    n_recent: int = 0
    n_stopped: int = 0
    reason: str = ""

    @property
    def score(self) -> float:
        return sum(t.points for t in self.trials)

    @property
    def enrollment(self) -> int:
        return sum(t.trial.enrollment for t in self.trials)

    @property
    def breakdown_text(self) -> str:
        """e.g. 'Live trial x4 = +12; Started in last 3 years x4 = +4; ... => total 18'"""
        parts = [f"{label} x{c} = {p:+g}" for label, (c, p) in self.breakdown.items()]
        return "; ".join(parts) + f"  =>  total {self.score:g}"


def build_reason(r: SponsorResult, cfg: Config) -> str:
    bits = [f"{r.n_active} of {len(r.trials)} Phase 2 UC trial(s) active now"]
    if r.n_recent:
        bits.append(f"{r.n_recent} started in the last {cfg.recent_years} years")
    if r.n_stopped:
        bits.append(f"{r.n_stopped} terminated/withdrawn/suspended (scored 0)")
    if r.n_active == 0:
        bits.append("no live programme, so ranked on past activity only")
    return "; ".join(bits)


def rank_sponsors(trials: List[Trial], cfg: Config) -> List[SponsorResult]:
    groups, names = defaultdict(list), defaultdict(Counter)
    forced = {}
    for t in trials:
        key, display = group_name(t.sponsor, cfg)
        groups[key].append(TrialScore(t, score_trial(t, cfg)))
        names[key][t.sponsor] += 1
        if display:
            forced[key] = display

    results = []
    for key, scored in groups.items():
        r = SponsorResult(name=forced.get(key) or names[key].most_common(1)[0][0],
                          trials=scored)
        for ts in scored:
            for pts, label in ts.awards:
                row = r.breakdown.setdefault(label, [0, 0.0])
                row[0] += 1
                row[1] += pts
            t = ts.trial
            r.n_active += t.status in ACTIVE_STATUSES
            r.n_stopped += t.status in DEAD_STATUSES
            r.n_recent += t.status not in DEAD_STATUSES and is_recent(t, cfg)
        r.breakdown = OrderedDict(sorted(r.breakdown.items(), key=lambda kv: -kv[1][1]))
        r.reason = build_reason(r, cfg)
        results.append(r)

    # Tie-breaks: more live trials, then more patients, then name (so order is stable).
    results.sort(key=lambda r: (-r.score, -r.n_active, -r.enrollment, r.name))
    for i, r in enumerate(results, 1):
        r.rank = i
    return results
