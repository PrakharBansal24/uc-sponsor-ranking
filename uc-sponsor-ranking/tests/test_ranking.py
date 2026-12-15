"""Run from the project folder:  python3 tests/test_ranking.py
Uses synthetic data (tests/fixture.json) plus, if present, the real CSV export."""
import os
import sys
from datetime import date

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)

from uc_sponsors import data, filters, scoring  # noqa: E402
from uc_sponsors.config import Config  # noqa: E402
from uc_sponsors.filters import apply_filters, trial_filter  # noqa: E402
from uc_sponsors.ranking import rank_sponsors, sponsor_key  # noqa: E402
from uc_sponsors.scoring import scoring_rule  # noqa: E402

TODAY = date(2026, 12, 14)


def run(cfg=None, path=os.path.join(ROOT, "tests", "fixture.json")):
    cfg = cfg or Config(as_of=TODAY)
    kept, funnel = apply_filters(data.load_api_json(path), cfg)
    return rank_sponsors(kept, cfg), kept, funnel


# 1. Basic ranking, filtering and points explanation --------------------------------
results, kept, funnel = run()
assert {t.nct for t in kept} == {f"NCT0000000{i}" for i in (1, 2, 3, 4, 5)}, "UC, Phase 2, industry only"
assert [r.name for r in results] == ["Beta Bio", "Alpha Pharma", "Gamma Therapeutics"]
assert [r.score for r in results] == [8.0, 5.0, 0.0]
beta = results[0]
assert beta.breakdown["Live trial"] == [2, 6.0]
assert beta.breakdown["Started in last 3 years"] == [2, 2.0]
assert "total 8" in beta.breakdown_text
assert results[2].n_stopped == 1 and results[2].score == 0   # stopped trial earns nothing

# 2. Config switches --------------------------------------------------------------------
res_all, _, _ = run(Config(as_of=TODAY, industry_only=False))
assert "Some University" in [r.name for r in res_all]
res_w, _, _ = run(Config(as_of=TODAY, weights={**Config().weights, "live_trial": 10.0}))
assert res_w[0].score == 2 * 11  # two live recent trials: (10 + 1) each

# 3. Name merging and duplicates --------------------------------------------------------
assert sponsor_key("Pfizer Inc.") == sponsor_key("Pfizer") == "pfizer"
dup = data.load_api_json(os.path.join(ROOT, "tests", "fixture.json"))
dup += dup[:2]
kept_dup, fun_dup = apply_filters(dup, Config(as_of=TODAY))
assert len(kept_dup) == len(kept) and any("Duplicate" in f[0] for f in fun_dup)

# 4. EXTENSION TEST: add a filter and a rule WITHOUT editing any existing code --------------
@trial_filter
def temp_only_big(t, cfg):
    """TEST ONLY: enrolment of at least 150."""
    return t.enrollment >= 150


res_f, kept_f, _ = run()
assert all(t.enrollment >= 150 for t in kept_f)
filters.FILTERS.remove(temp_only_big)          # remove again so other tests are unaffected


@scoring_rule
def temp_bonus(t, cfg):
    """TEST ONLY: +10 for one specific trial."""
    return [(10.0, "Test bonus")] if t.nct == "NCT00000005" else []


res_r, _, _ = run()
assert res_r[0].name == "Gamma Therapeutics" and res_r[0].score == 10
assert "Test bonus" in res_r[0].breakdown
scoring.RULES.remove(temp_bonus)

# 5. Real data regression (only if the CSV export is in the repo) -------------------------
csv_path = os.path.join(ROOT, "data", "ctg-studies-export.csv")
if os.path.exists(csv_path):
    cfg = Config(as_of=date(2026, 12, 15))
    kept, _ = apply_filters(data.load_csv(csv_path), cfg)
    real = {r.name: r for r in rank_sponsors(kept, cfg)}
    assert real["Eli Lilly and Company"].score == 18   # 4 live x3 + 4 recent x1 + 2 completed x1
    assert real["Pfizer"].score == 13                  # 2 live x3 + 6 completed x1 + 1 recent x1
    print("real-data checks passed")

print("all tests passed")
