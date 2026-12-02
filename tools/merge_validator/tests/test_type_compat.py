import pandas as pd
import pytest

from tools.merge_validator.core.type_compat import analyze_key_compat, infer_key_type


def test_infer_types():
    assert infer_key_type(pd.Series([1, 2, 3])) == "int"
    assert infer_key_type(pd.Series([1.5, 2.5])) == "float"
    assert infer_key_type(pd.Series(["2024-01-01", "2024-02-01"])) == "date"
    assert infer_key_type(pd.Series(["a", "b"])) == "string"


def test_same_types_ok():
    df = pd.DataFrame({"a": [1, 2, 3]})
    compat = analyze_key_compat(df, "a", df.copy(), "a")
    assert compat.level == "ok"
    assert compat.left_type == compat.right_type == "int"


def test_int_vs_float_warns():
    left = pd.DataFrame({"id": [1, 2, 3]})
    right = pd.DataFrame({"id": [1.0, 2.0, 3.0]})
    compat = analyze_key_compat(left, "id", right, "id")
    assert compat.level == "warn"


def test_string_vs_int_errors():
    left = pd.DataFrame({"id": ["a", "b"]})
    right = pd.DataFrame({"id": [1, 2]})
    compat = analyze_key_compat(left, "id", right, "id")
    assert compat.level == "error"


def test_case_variants_detected():
    left = pd.DataFrame({"ville": ["Paris", "Lyon", "Nice"]})
    right = pd.DataFrame({"ville": ["paris", "lyon", "nice"]})
    compat = analyze_key_compat(left, "ville", right, "ville")
    assert compat.case_variants >= 1
    assert compat.level == "ok"  # same type, but variants flagged


def test_space_variants_detected():
    left = pd.DataFrame({"ville": ["Paris", "Lyon"]})
    right = pd.DataFrame({"ville": [" Paris", "Lyon"]})
    compat = analyze_key_compat(left, "ville", right, "ville")
    assert compat.space_variants >= 1
