from dataclasses import dataclass
from datetime import date
from typing import List, Optional


@dataclass
class Trial:
    """One clinical trial, in the same shape whether it came from the API or a CSV."""
    nct: str
    title: str
    sponsor: str
    sponsor_class: str          # INDUSTRY, NIH, OTHER, ...
    status: str                 # RECRUITING, COMPLETED, ...
    phases: List[str]           # e.g. ["PHASE1", "PHASE2"]
    conditions: List[str]
    start: Optional[date]
    enrollment: int
