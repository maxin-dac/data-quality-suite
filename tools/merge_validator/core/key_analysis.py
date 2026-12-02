"""Merge Validator - key overlap, cardinality and orphan analysis."""
from __future__ import annotations

from dataclasses import dataclass, asdict, field
from typing import Any

import pandas as pd


@dataclass
class KeyAnalysis:
    left_column: str
    right_column: str
    left_rows: int
    right_rows: int
    left_unique: int
    right_unique: int
    matched_left_values: int
    matched_right_values: int
    left_only_values: int
    right_only_values: int
    match_rate_left: float
    match_rate_right: float
    jaccard: float
    relation: str  # 1-1 | 1-N | N-1 | N-N
    orphan_left_rows: int
    orphan_right_rows: int
    sample_left_only: list = field(default_factory=list)
    sample_right_only: list = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _key_series(df: pd.DataFrame, key: str) -> pd.Series:
    """Canonical key values for cross-dtype matching.

    Fully-numeric columns are canonicalized (1, 1.0 and "1" all become "1",
    exactly like a native pandas numeric merge); string columns stay raw so
    case/whitespace variants surface as orphans instead of matching.
    """
    s = df[key]
    non_null = s.dropna()
    if len(non_null):
        num = pd.to_numeric(non_null, errors="coerce")
        if num.notna().all():
            if ((num - num.round()).abs() < 1e-9).all():
                return num.round().astype("Int64").astype("string")
            return num.astype("string")
    return non_null.astype("string")


def analyze_keys(
    df_a: pd.DataFrame,
    key_a: str,
    df_b: pd.DataFrame,
    key_b: str,
) -> KeyAnalysis:
    a = _key_series(df_a, key_a)
    b = _key_series(df_b, key_b)
    a_set, b_set = set(a), set(b)

    inter = a_set & b_set
    left_only = a_set - b_set
    right_only = b_set - a_set
    union = a_set | b_set

    left_unique, right_unique = len(a_set), len(b_set)
    match_rate_left = len(inter) / left_unique if left_unique else 0.0
    match_rate_right = len(inter) / right_unique if right_unique else 0.0

    if len(inter) == 0:
        relation = "none"
    else:
        # row-level duplication: which side repeats key values
        left_dup = len(a) > left_unique
        right_dup = len(b) > right_unique
        if left_dup and right_dup:
            relation = "N-N"
        elif right_dup:
            relation = "1-N"
        elif left_dup:
            relation = "N-1"
        else:
            relation = "1-1"

    orphan_left_rows = int((~a.isin(b_set)).sum())
    orphan_right_rows = int((~b.isin(a_set)).sum())

    return KeyAnalysis(
        left_column=key_a,
        right_column=key_b,
        left_rows=int(len(df_a)),
        right_rows=int(len(df_b)),
        left_unique=left_unique,
        right_unique=right_unique,
        matched_left_values=len(inter),
        matched_right_values=len(inter),
        left_only_values=len(left_only),
        right_only_values=len(right_only),
        match_rate_left=round(match_rate_left, 4),
        match_rate_right=round(match_rate_right, 4),
        jaccard=round(len(inter) / len(union), 4) if union else 0.0,
        relation=relation,
        orphan_left_rows=orphan_left_rows,
        orphan_right_rows=orphan_right_rows,
        sample_left_only=sorted(left_only)[:8],
        sample_right_only=sorted(right_only)[:8],
    )


def suggest_keys(df_a: pd.DataFrame, df_b: pd.DataFrame) -> list[dict[str, Any]]:
    """Rank same-name columns by join potential (match rate x uniqueness)."""
    suggestions: list[dict[str, Any]] = []
    for column in df_a.columns:
        if column not in df_b.columns:
            continue
        try:
            analysis = analyze_keys(df_a, column, df_b, column)
        except Exception:
            continue
        if analysis.matched_left_values == 0 and analysis.match_rate_left == 0:
            continue
        potential = (
            min(analysis.match_rate_left, analysis.match_rate_right)
            * (analysis.left_unique + analysis.right_unique) / 2
        )
        suggestions.append(
            {
                "column": column,
                "match_rate_left": analysis.match_rate_left,
                "match_rate_right": analysis.match_rate_right,
                "left_unique": analysis.left_unique,
                "right_unique": analysis.right_unique,
                "relation": analysis.relation,
                "potential": round(float(potential), 2),
            }
        )
    suggestions.sort(key=lambda s: s["potential"], reverse=True)
    return suggestions
