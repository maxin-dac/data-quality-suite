import pandas as pd
import pytest

from tools.csv_profiler.core.profiler import profile_column, profile_dataframe


def test_numeric_column_stats():
    s = pd.Series([1, 2, 3, 4, 5], name="n")
    col = profile_column(s)
    assert col.dtype_inferred == "int"
    assert col.null_count == 0
    assert col.unique_count == 5
    assert col.min == 1 and col.max == 5
    assert col.mean == 3
    assert col.quality_score == 100
    assert col.issues == []


def test_null_tokens_counted():
    s = pd.Series(["a", "N/A", "", None, "b"], name="s")
    col = profile_column(s)
    # "N/A", "" and None are null-like; "a" and "b" are not
    assert col.null_count == 3
    assert col.null_rate == pytest.approx(0.6)


def test_mixed_types_detected():
    s = pd.Series(["1", "2", "3", "abc", "5", "6"], name="m")
    col = profile_column(s)
    assert col.dtype_inferred in {"string", "float"}
    assert "mixed_types" in col.issues


def test_whitespace_and_case_issues():
    s = pd.Series(["Paris", " Lyon", "paris", "PARIS", "nice", "nice "], name="city")
    col = profile_column(s)
    assert "whitespace" in col.issues
    assert "case_dupes" in col.issues


def test_constant_column_flagged():
    s = pd.Series(["x"] * 10, name="const")
    col = profile_column(s)
    assert "constant" in col.issues
    assert col.quality_score < 100


def test_email_pattern_detected():
    s = pd.Series(["a@b.fr", "c@d.com", "e@f.org", "g@h.net"], name="mail")
    col = profile_column(s)
    assert col.pattern_name == "email"
    assert col.pattern_confidence >= 0.8


def test_identifier_flag():
    s = pd.Series([f"user_{i}" for i in range(50)], name="login")
    col = profile_column(s)
    assert col.cardinality_ratio > 0.9
    assert "identifier" in col.issues


def test_dataset_profile_global():
    df = pd.DataFrame(
        {
            "a": [1, 2, 3, 4],
            "b": [1, 1, 1, 1],
            "c": ["2024-01-01", "2024-01-02", "2024-01-03", "2024-01-04"],
        }
    )
    p = profile_dataframe(df, filename="test.csv")
    assert p.rows == 4 and p.cols == 3
    assert p.duplicate_row_count == 0
    assert 0 <= p.quality_score <= 100
    assert p.total_cells == 12
    # constant column pulls the average below 100
    assert p.quality_score < 100


def test_duplicate_rows_counted():
    df = pd.DataFrame({"a": [1, 2, 2, 3, 3, 3]})
    p = profile_dataframe(df)
    # duplicated(keep=False) counts every copy of a duplicated row
    assert p.duplicate_row_count == 5
