import pandas as pd

from tools.csv_profiler.core.profiler import profile_dataframe
from tools.csv_profiler.core.recommendations import build_recommendations


def test_duplicates_recommendation():
    df = pd.DataFrame({"a": [1, 1, 2, 3], "b": ["x", "x", "y", "z"]})
    profile = profile_dataframe(df)
    recs = build_recommendations(profile)
    codes = [r.code for r in recs]
    assert "duplicates" in codes
    dup = next(r for r in recs if r.code == "duplicates")
    assert dup.tool == "csv-cleaner"
    assert dup.params["count"] == 2


def test_pii_recommendation_for_emails():
    df = pd.DataFrame(
        {"mail": [f"user{i}@mail.com" for i in range(30)],
         "age": [30, 41, 52, 33, 44] * 6}
    )
    profile = profile_dataframe(df)
    recs = build_recommendations(profile)
    pii = next((r for r in recs if r.code == "pii"), None)
    assert pii is not None
    assert pii.tool == "privacy-risk-lens"
    assert "mail" in pii.columns


def test_contract_ok_when_clean():
    df = pd.DataFrame(
        {"id": range(20), "cat": ["a", "b", "c"] * 6 + ["a", "b"], "n": [i * 1.5 for i in range(20)]}
    )
    profile = profile_dataframe(df)
    recs = build_recommendations(profile)
    codes = [r.code for r in recs]
    assert "contract_ok" in codes
    assert "contract_fix" not in codes


def test_severities_sorted():
    df = pd.DataFrame(
        {"a": ["1", "x", None, " 3", "4"], "mail": ["a@b.fr", "c@d.fr", None, "e@f.fr", "g@h.fr"]}
    )
    profile = profile_dataframe(df)
    recs = build_recommendations(profile)
    order = {"high": 0, "medium": 1, "low": 2, "info": 3}
    ranks = [order[r.severity] for r in recs]
    assert ranks == sorted(ranks)
