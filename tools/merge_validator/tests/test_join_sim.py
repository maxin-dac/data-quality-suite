import pandas as pd
import pytest

from tools.merge_validator.core.join_sim import simulate_join


def _orders():
    return pd.DataFrame(
        {"client_id": ["c1", "c2", "c3", "c4", "c1"], "amount": [10, 20, 30, 40, 50]}
    )


def _clients():
    return pd.DataFrame(
        {"client_id": ["c1", "c2", "c3", "c5"],
         "nom": ["Alice", "Bob", "Carol", "Eve"],
         "ville": ["Paris", "Lyon", "Nice", "Lille"]}
    )


def test_inner_join_row_count():
    result = simulate_join(_orders(), "client_id", _clients(), "client_id", how="inner")
    # c1 matches twice, c2 and c3 once, c4 dropped -> 4 rows
    assert result.rows_out == 4
    assert result.rows_left == 5 and result.rows_right == 4


def test_left_join_inflation():
    result = simulate_join(_orders(), "client_id", _clients(), "client_id", how="left")
    # all 5 left rows survive, c1 doubled by two matches
    assert result.rows_out == 5
    assert result.inflation == pytest.approx(1.0)


def test_left_join_null_leak_on_unmatched():
    result = simulate_join(_orders(), "client_id", _clients(), "client_id", how="left")
    # c4 has no match -> nom/ville null for that row
    assert "nom" in result.null_leaks
    assert result.null_leaks["nom"] > 0


def test_duplicated_matches_counted():
    # the right side repeats c1: each left c1 row matches twice -> fan-out
    orders = pd.DataFrame({"client_id": ["c1", "c2"], "amount": [10, 20]})
    clients = pd.DataFrame(
        {"client_id": ["c1", "c1", "c2"], "nom": ["A", "A bis", "B"]}
    )
    result = simulate_join(orders, "client_id", clients, "client_id", how="inner")
    assert result.rows_out == 3  # c1 x2 + c2
    assert result.duplicated_left_rows == 1


def test_column_collision_flagged():
    left = pd.DataFrame({"k": ["a"], "valeur": [1]})
    right = pd.DataFrame({"k": ["a"], "valeur": [2]})
    result = simulate_join(left, "k", right, "k", how="inner")
    assert result.collided_columns == ["valeur"]


def test_cross_dtype_join_matches():
    left = pd.DataFrame({"id": [1, 2, 3]})
    right = pd.DataFrame({"id": ["1", "2", "3"], "x": [10, 20, 30]})
    result = simulate_join(left, "id", right, "id", how="inner")
    # normalized string keys: all 3 match
    assert result.rows_out == 3


def test_unknown_join_type_raises():
    with pytest.raises(ValueError):
        simulate_join(_orders(), "client_id", _clients(), "client_id", how="cross")


def test_outer_join_includes_both_sides():
    result = simulate_join(_orders(), "client_id", _clients(), "client_id", how="outer")
    assert result.rows_out >= 6  # 5 left rows + c5-only right row
