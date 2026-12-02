"""CSV Profiler - inter-column correlation detection.

Three families of association are computed, matching the logical type of the
columns involved:

- numeric / numeric : Pearson r
- categorical / categorical : Cramer's V (chi-square based, no scipy needed)
- categorical / numeric : correlation ratio eta

Only pairs above a strength threshold are reported, strongest first.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Optional

import numpy as np
import pandas as pd

from .profiler import ColumnProfile, _null_mask


@dataclass
class CorrelationPair:
    left: str
    right: str
    family: str  # numeric | categorical | mixed
    method: str  # pearson | cramers_v | eta
    strength: float
    direction: Optional[str]  # positive | negative | None


def pearson(a: pd.Series, b: pd.Series) -> float:
    x = pd.to_numeric(a, errors="coerce")
    y = pd.to_numeric(b, errors="coerce")
    mask = x.notna() & y.notna()
    if mask.sum() < 3:
        return 0.0
    xv, yv = x[mask].astype(float), y[mask].astype(float)
    if xv.std() == 0 or yv.std() == 0:
        return 0.0
    return float(np.corrcoef(xv, yv)[0, 1])


def cramers_v(a: pd.Series, b: pd.Series) -> float:
    """Cramer's V without bias correction (documented simplification)."""
    mask = a.notna() & b.notna()
    if mask.sum() < 5:
        return 0.0
    table = pd.crosstab(a[mask], b[mask])
    n = table.to_numpy().sum()
    if n == 0 or table.shape[0] < 2 or table.shape[1] < 2:
        return 0.0
    row_sums = table.sum(axis=1).to_numpy()
    col_sums = table.sum(axis=0).to_numpy()
    expected = np.outer(row_sums, col_sums) / n
    chi2 = float(((table.to_numpy() - expected) ** 2 / expected).sum())
    r, c = table.shape
    denom = n * (min(r, c) - 1)
    if denom <= 0:
        return 0.0
    return float(np.sqrt(chi2 / denom))


def correlation_ratio(categories: pd.Series, values: pd.Series) -> float:
    """eta: how much of a numeric column's variance is explained by a category."""
    mask = categories.notna() & values.notna()
    if mask.sum() < 5:
        return 0.0
    cat = categories[mask]
    val = pd.to_numeric(values[mask], errors="coerce")
    valid = val.notna()
    cat, val = cat[valid], val[valid]
    if len(val) < 5:
        return 0.0
    overall_var = float(val.var())
    if overall_var == 0:
        return 0.0
    grouped = val.groupby(cat)
    between = float(
        sum(len(g) * (float(g.mean()) - float(val.mean())) ** 2 for _, g in grouped)
    )
    return float(np.sqrt(between / (len(val) * overall_var)))


def _numeric_columns(df: pd.DataFrame, profiles: list[ColumnProfile]) -> list[str]:
    numeric_types = {"int", "float"}
    return [
        c.name
        for c in profiles
        if c.name in df.columns
        and (c.dtype_inferred in numeric_types or c.min is not None)
    ]


def _categorical_columns(
    df: pd.DataFrame, profiles: list[ColumnProfile], max_cardinality: int = 50
) -> list[str]:
    return [
        c.name
        for c in profiles
        if c.name in df.columns
        and c.dtype_inferred in {"categorical", "bool"}
        and c.unique_count <= max_cardinality
    ]


def find_correlations(
    df: pd.DataFrame,
    profiles: list[ColumnProfile],
    min_strength: float = 0.6,
    max_pairs: int = 40,
) -> list[CorrelationPair]:
    pairs: list[CorrelationPair] = []
    numeric_cols = _numeric_columns(df, profiles)
    categorical_cols = _categorical_columns(df, profiles)

    # numeric / numeric : Pearson
    for i, a in enumerate(numeric_cols):
        for b in numeric_cols[i + 1:]:
            r = pearson(df[a], df[b])
            if abs(r) >= min_strength:
                pairs.append(
                    CorrelationPair(
                        left=a,
                        right=b,
                        family="numeric",
                        method="pearson",
                        strength=round(abs(r), 3),
                        direction="positive" if r >= 0 else "negative",
                    )
                )

    # categorical / categorical : Cramer's V
    for i, a in enumerate(categorical_cols):
        for b in categorical_cols[i + 1:]:
            v = cramers_v(df[a].astype(str), df[b].astype(str))
            if v >= min_strength:
                pairs.append(
                    CorrelationPair(
                        left=a,
                        right=b,
                        family="categorical",
                        method="cramers_v",
                        strength=round(v, 3),
                        direction=None,
                    )
                )

    # categorical / numeric : correlation ratio
    for cat in categorical_cols:
        for num in numeric_cols:
            eta = correlation_ratio(df[cat].astype(str), df[num])
            if eta >= min_strength:
                pairs.append(
                    CorrelationPair(
                        left=cat,
                        right=num,
                        family="mixed",
                        method="eta",
                        strength=round(eta, 3),
                        direction=None,
                    )
                )

    pairs.sort(key=lambda p: p.strength, reverse=True)
    return pairs[:max_pairs]


def pairs_to_dicts(pairs: list[CorrelationPair]) -> list[dict[str, Any]]:
    return [asdict(p) for p in pairs]
