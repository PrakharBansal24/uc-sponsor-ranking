"""Getting trials in: the live API (default), a saved API JSON, or a website CSV export.

Everything here only *reads and reshapes*. Deciding which trials count is done in
filters.py, so the data loaders never need to change when the rules do.
"""
import csv
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from typing import List, Optional

from .models import Trial

API = "https://clinicaltrials.gov/api/v2/studies"


def parse_date(s: Optional[str]) -> Optional[date]:
    """Registry dates are 'YYYY-MM' or 'YYYY-MM-DD'. Missing/odd values give None."""
    if not s:
        return None
    try:
        p = [int(x) for x in s.split("-")]
        return date(p[0], p[1] if len(p) > 1 else 1, p[2] if len(p) > 2 else 1)
    except (ValueError, IndexError):
        return None


# ---------- live API ----------

def fetch_api_studies(page_size: int = 1000, max_pages: int = 20) -> list:
    """Download all Phase 2 ulcerative colitis studies, following pagination."""
    studies, token = [], None
    for _ in range(max_pages):
        params = {
            "query.cond": "ulcerative colitis",
            "filter.advanced": "AREA[Phase]PHASE2",
            "pageSize": page_size,
            "format": "json",
        }
        if token:
            params["pageToken"] = token
        url = f"{API}?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(url, headers={"User-Agent": "uc-sponsor-ranking/1.0"})
        data = None
        for attempt in range(4):  # retry transient errors
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    data = json.load(r)
                break
            except (urllib.error.URLError, TimeoutError) as e:
                if attempt == 3:
                    raise SystemExit(f"API request failed after 4 tries: {e}")
                time.sleep(2 ** attempt)
        studies.extend(data.get("studies", []))
        token = data.get("nextPageToken")
        if not token:
            break
        time.sleep(0.3)  # be polite to a public API
    return studies


def trial_from_api(study: dict) -> Trial:
    p = study.get("protocolSection", {})
    ident = p.get("identificationModule", {})
    status = p.get("statusModule", {})
    design = p.get("designModule", {})
    sponsor = p.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {})
    return Trial(
        nct=ident.get("nctId", ""),
        title=ident.get("briefTitle", ""),
        sponsor=(sponsor.get("name") or "").strip(),
        sponsor_class=sponsor.get("class", "UNKNOWN"),
        status=status.get("overallStatus", "UNKNOWN"),
        phases=design.get("phases", []),
        conditions=p.get("conditionsModule", {}).get("conditions", []),
        start=parse_date(status.get("startDateStruct", {}).get("date")),
        enrollment=design.get("enrollmentInfo", {}).get("count") or 0,
    )


def load_api_json(path: str) -> List[Trial]:
    """A saved API response ({'studies': [...]}), used for offline tests."""
    with open(path) as f:
        return [trial_from_api(s) for s in json.load(f)["studies"]]


# ---------- website CSV export ----------

def load_csv(path: str) -> List[Trial]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        out = []
        for r in csv.DictReader(f):
            try:
                enrol = int(r["Enrollment"])
            except ValueError:
                enrol = 0
            out.append(Trial(
                nct=r["NCT Number"],
                title=r["Study Title"],
                sponsor=r["Sponsor"].strip(),
                sponsor_class=r["Funder Type"] or "UNKNOWN",
                status=r["Study Status"] or "UNKNOWN",
                phases=r["Phases"].split("|"),
                conditions=r["Conditions"].split("|"),
                start=parse_date(r["Start Date"]),
                enrollment=enrol,
            ))
    return out


def fetch_api_trials() -> List[Trial]:
    return [trial_from_api(s) for s in fetch_api_studies()]
