import pandas as pd
import pytest

from tools.csv_profiler.core.correlations import (
    correlation_ratio,
    cramers_v,
    find_correlations,
    pearson,
)
from tools.csv_profiler.core.profiler import profile_dataframe


def test_pearson_positive():
    a = pd.Series([1, 2, 3, 4, 5, 6, 7, 8])
    b = pd.Series([2, 4, 6, 8, 10, 12, 14, 16])
    assert pearson(a, b) == pytest.approx(1.0)


def test_pearson_negative():
    a = pd.Series([1, 2, 3, 4, 5, 6, 7, 8])
    b = pd.Series([8, 7, 6, 5, 4, 3, 2, 1])
    assert pearson(a, b) == pytest.approx(-1.0)


def test_pearson_degenerate():
    a = pd.Series([1, 1, 1])
    b = pd.Series([1, 2, 3])
    assert pearson(a, b) == 0.0


def test_cramers_v_perfect():
    a = pd.Series(["x"] * 10 + ["y"] * 10)
    b = pd.Series(["p"] * 10 + ["q"] * 10)
    assert cramers_v(a, b) == pytest.approx(1.0)


def test_cramers_v_independent():
    # diagonal table: no association
    a = pd.Series(["x", "y", "x", "y"])
    b = pd.Series(["p", "p", "q", "q"])
    assert cramers_v(a, b) < 0.1


def test_eta_strong():
    cats = pd.Series(["a", "a", "a", "b", "b", "b"])
    vals = pd.Series([10.0, 11.0, 12.0, 100.0, 101.0, 102.0])
    assert correlation_ratio(cats, vals) > 0.9


def test_eta_weak():
    import numpy as np
    rng = np.random.default_rng(42)
    cats = pd.Series(["a", "b"] * 50)
    vals = pd.Series(rng.normal(0, 1, 100))
    assert correlation_ratio(cats, vals) < 0.3


def test_find_correlations_numeric_pair():
    df = pd.DataFrame(
        {
            "x": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
            "y": [2, 4, 6, 8, 10, 12, 14, 16, 18, 20],
            "z": [10, 9, 8, 7, 6, 5, 4, 3, 2, 1],
        }
    )
    profile = profile_dataframe(df)
    pairs = find_correlations(df, profile.columns)
    names = {(p.left, p.right) for p in pairs}
    assert ("x", "y") in names
    assert ("x", "z") in names
    xy = next(p for p in pairs if {p.left, p.right} == {"x", "y"})
    assert xy.method == "pearson"
    assert xy.direction == "positive"


def test_find_correlations_categorical_pair():
    df = pd.DataFrame(
        {
            "cat": ["a", "a", "a", "b", "b", "b", "c", "c", "c", "c"],
            "num": [1.0, 1.2, 0.8, 50.0, 51.0, 49.5, 200.0, 199.0, 201.0, 200.5],
        }
    )
    profile = profile_dataframe(df)
    pairs = find_correlations(df, profile.columns, min_strength=0.5)
    assert any(p.method == "eta" for p in pairs)
