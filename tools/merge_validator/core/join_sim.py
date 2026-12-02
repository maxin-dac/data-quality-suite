"""Merge Validator - join simulation.

Simulates inner / left / right / outer joins and measures what the join
actually costs: row inflation, rows lost, NULL leaks per right-side
column, duplicated matches and column-name collisions.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict, field
from typing import Any

import pandas as pd

from .key_analysis import _key_series

JOIN_TYPES = ("inner", "left", "right", "outer")


@dataclass
class JoinResult:
    how: str
    rows_left: int
    rows_right: int
    rows_out: int
    inflation: float          # rows_out / rows of the preserved side
    duplicated_left_rows: int  # left rows matched more than once on the right
    null_leaks: dict = field(default_factory=dict)   # column -> share of nulls
    collided_columns: list = field(default_factory=list)  # renamed to _x/_y
    preview: Any = None       # first rows, set by the UI layer

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d.pop("preview", None)
        return d


def _duplicated_matches(df_a: pd.DataFrame, key_a: str, df_b: pd.DataFrame, key_b: str) -> int:
    a = _key_series(df_a, key_a)
    b = _key_series(df_b, key_b)
    b_counts = b.value_counts()
    return int(a.map(lambda v: max(int(b_counts.get(v, 0)) - 1, 0)).sum())


def simulate_join(
    df_a: pd.DataFrame,
    key_a: str,
    df_b: pd.DataFrame,
    key_b: str,
    how: str = "left",
    suffixes: tuple[str, str] = ("_x", "_y"),
    preview_rows: int | None = 50,
) -> JoinResult:
    if how not in JOIN_TYPES:
        raise ValueError(f"unknown join type: {how}")

    # join on normalized string keys so cross-dtype keys still match
    left = df_a.copy()
    right = df_b.copy()
    left["__merge_key__"] = _key_series(df_a, key_a)
    right["__merge_key__"] = _key_series(df_b, key_b)

    collided = [
        c for c in df_a.columns
        if c in df_b.columns and c not in (key_a, key_b) and c != "__merge_key__"
    ]

    out = left.merge(
        right,
        left_on="__merge_key__",
        right_on="__merge_key__",
        how=how,
        suffixes=suffixes,
    )
    out = out.drop(columns=["__merge_key__"], errors="ignore")

    preserved_rows = {"left": len(df_a), "right": len(df_b)}.get(how, len(df_a))
    inflation = len(out) / preserved_rows if preserved_rows else 0.0

    # NULL leaks: columns mostly non-null in B that became heavily null in
    # the output - the signature of unmatched rows (left/outer joins)
    null_leaks: dict[str, float] = {}
    if how in {"left", "outer"}:
        for column in df_b.columns:
            if column in (key_b, "__merge_key__"):
                continue
            target = column
            if column in collided:
                target = f"{column}{suffixes[1]}"
            elif column in df_a.columns:
                continue  # only reachable for the key columns (same name)
            if target not in out.columns:
                continue
            before = float(df_b[column].isna().mean()) if len(df_b) else 0.0
            after = float(out[target].isna().mean()) if len(out) else 0.0
            leak = after - before
            if leak > 0.01:
                null_leaks[str(target)] = round(float(leak), 4)

    return JoinResult(
        how=how,
        rows_left=int(len(df_a)),
        rows_right=int(len(df_b)),
        rows_out=int(len(out)),
        inflation=round(float(inflation), 4),
        duplicated_left_rows=_duplicated_matches(df_a, key_a, df_b, key_b),
        null_leaks=null_leaks,
        collided_columns=collided,
        preview=out.head(preview_rows) if preview_rows else out,
    )
