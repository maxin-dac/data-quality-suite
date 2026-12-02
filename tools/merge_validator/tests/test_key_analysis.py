import pandas as pd
import pytest

from tools.merge_validator.core.key_analysis import analyze_keys, suggest_keys


def _orders():
    return pd.DataFrame(
        {"client_id": ["c1", "c2", "c3", "c4", "c1"], "amount": [10, 20, 30, 40, 50]}
    )


def _clients():
    return pd.DataFrame(
        {"client_id": ["c1", "c2", "c3", "c5"], "name": ["Alice", "Bob", "Carol", "Eve"]}
    )


def test_key_overlap_counts():
    a = analyze_keys(_orders(), "client_id", _clients(), "client_id")
    # c1, c2, c3 match; c4 only left; c5 only right
    assert a.left_unique == 4
    assert a.right_unique == 4
    assert a.matched_left_values == 3
    assert a.left_only_values == 1
    assert a.right_only_values == 1
    assert a.match_rate_left == pytest.approx(0.75)
    assert a.jaccard == pytest.approx(3 / 5)


def test_orphan_rows_counted():
    a = analyze_keys(_orders(), "client_id", _clients(), "client_id")
    # rows with c4 (1 row) have no match; right c5 has no match
    assert a.orphan_left_rows == 1
    assert a.orphan_right_rows == 1


def test_relation_n_to_one():
    # left repeats c1 (2 rows -> 1 client), right keys are unique: N-1
    a = analyze_keys(_orders(), "client_id", _clients(), "client_id")
    assert a.relation == "N-1"


def test_relation_one_to_many():
    # right repeats c1 (2 client rows for one order key): 1-N
    orders = pd.DataFrame({"client_id": ["c1", "c2", "c3"]})
    clients = pd.DataFrame({"client_id": ["c1", "c1", "c2", "c3"]})
    a = analyze_keys(orders, "client_id", clients, "client_id")
    assert a.relation == "1-N"


def test_relation_one_to_one():
    left = pd.DataFrame({"k": ["a", "b", "c"]})
    right = pd.DataFrame({"k": ["a", "b", "c"]})
    assert analyze_keys(left, "k", right, "k").relation == "1-1"


def test_relation_none():
    left = pd.DataFrame({"k": ["a", "b"]})
    right = pd.DataFrame({"k": ["x", "y"]})
    assert analyze_keys(left, "k", right, "k").relation == "none"


def test_cross_dtype_keys_match():
    # 1 (int) vs "1" (string) still match on normalized keys
    left = pd.DataFrame({"id": [1, 2, 3]})
    right = pd.DataFrame({"id": ["1", "2", "3"]})
    a = analyze_keys(left, "id", right, "id")
    assert a.matched_left_values == 3


def test_suggest_keys_ranks():
    suggestions = suggest_keys(_orders(), _clients())
    assert suggestions[0]["column"] == "client_id"
    assert suggestions[0]["match_rate_left"] == pytest.approx(0.75)
