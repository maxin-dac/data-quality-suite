from io import BytesIO

import pandas as pd

from tools.datadiff_storyteller.core.align import build_column_mappings
from tools.datadiff_storyteller.core.diff_engine import generate_findings
from tools.datadiff_storyteller.core.duckdb_profile import duckdb_profile
from tools.datadiff_storyteller.core.ingest import load_csv
from tools.datadiff_storyteller.core.profile import profile_dataframe


def test_null_increase_is_detected():
    df_baseline = pd.DataFrame({"phone": ["0601", None, "0603"]})
    df_compare = pd.DataFrame({"phone": [None, None, "0603"]})

    profile_baseline = profile_dataframe(df_baseline)
    profile_compare = profile_dataframe(df_compare)
    mappings = build_column_mappings(df_baseline, df_compare)

    findings = generate_findings(
        df_baseline,
        df_compare,
        profile_baseline,
        profile_compare,
        mappings,
        {"name": "v1", "rows": len(df_baseline)},
        {"name": "v2", "rows": len(df_compare)},
    )

    assert any(finding.category == "nulls" for finding in findings)


def test_added_column_is_detected():
    df_baseline = pd.DataFrame({"a": [1, 2]})
    df_compare = pd.DataFrame({"a": [1, 2], "b": [3, 4]})

    profile_baseline = profile_dataframe(df_baseline)
    profile_compare = profile_dataframe(df_compare)
    mappings = build_column_mappings(df_baseline, df_compare)

    findings = generate_findings(
        df_baseline,
        df_compare,
        profile_baseline,
        profile_compare,
        mappings,
        {"name": "v1", "rows": len(df_baseline)},
        {"name": "v2", "rows": len(df_compare)},
    )

    assert any(finding.category == "schema" and "added" in finding.id for finding in findings)


def test_unchanged_categories_are_not_reported_as_added_or_removed():
    baseline_values = [f"cat{index}" for index in range(20) for _ in range(100)] + ["rare"] * 99
    compare_values = ["cat0"] * 98 + [f"cat{index}" for index in range(1, 20) for _ in range(100)] + ["rare"] * 99
    baseline = pd.DataFrame({"status": baseline_values})
    compare = pd.DataFrame({"status": compare_values})

    findings = generate_findings(
        baseline,
        compare,
        profile_dataframe(baseline),
        profile_dataframe(compare),
        build_column_mappings(baseline, compare),
    )

    assert set(baseline_values) == set(compare_values)
    assert not any(finding.category == "distribution" for finding in findings)


def test_normalized_name_collisions_preserve_exact_column_matches():
    frame = pd.DataFrame({"a.b": [1], "a_b": [2]})

    mappings = build_column_mappings(frame, frame.copy())

    assert {(mapping.baseline_column, mapping.compare_column, mapping.mapping_type) for mapping in mappings} == {
        ("a.b", "a.b", "same"),
        ("a_b", "a_b", "same"),
    }


def test_substring_ca_does_not_trigger_negative_amount_rule():
    baseline = pd.DataFrame({"education_level": [20, 30]})
    compare = pd.DataFrame({"education_level": [20, -1]})

    findings = generate_findings(
        baseline,
        compare,
        profile_dataframe(baseline),
        profile_dataframe(compare),
        build_column_mappings(baseline, compare),
    )

    assert not any(finding.category == "business_rule" for finding in findings)


def test_ca_token_still_triggers_negative_amount_rule():
    baseline = pd.DataFrame({"total_ca": [20, 30]})
    compare = pd.DataFrame({"total_ca": [20, -1]})

    findings = generate_findings(
        baseline,
        compare,
        profile_dataframe(baseline),
        profile_dataframe(compare),
        build_column_mappings(baseline, compare),
    )

    assert any(finding.category == "business_rule" for finding in findings)


def test_header_only_csv_is_accepted():
    dataframe, metadata = load_csv(BytesIO(b"id,name\n"), sep=",")

    assert dataframe.empty
    assert list(dataframe.columns) == ["id", "name"]
    assert metadata["rows"] == 0


def test_duckdb_duplicate_rate_uses_non_null_row_count(tmp_path):
    csv_path = tmp_path / "duplicate_keys.csv"
    csv_path.write_text("id\nA\nA\nB\nC\n", encoding="utf-8")

    profile = duckdb_profile(csv_path)

    assert profile["key_duplicates"]["id"]["duplicate_rate"] == 0.25


def test_duckdb_profile_accepts_in_memory_dataframes():
    dataframe = pd.DataFrame({"id": ["A", "A", "B", "C"]})

    profile = duckdb_profile(dataframe)

    assert profile["rows"] == 4
    assert profile["key_duplicates"]["id"]["duplicate_rate"] == 0.25