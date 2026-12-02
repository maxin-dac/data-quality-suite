"""CSV Profiler - dataset and column profiling with quality scoring.

The profiler answers the question every Data Suite workflow starts with:
"what is inside this file?". It infers a logical type per column, computes
descriptive statistics, detects content patterns, scores quality per column
and per dataset, and collects issue codes that drive recommendations.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict
from typing import Any, Optional

import numpy as np
import pandas as pd


NULL_TOKENS = {"", "na", "n/a", "null", "none", "nan", "nil", "-", "--"}

PATTERNS: dict[str, re.Pattern[str]] = {
    "email": re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"),
    "phone_e164": re.compile(r"^\+?[1-9]\d{7,14}$"),
    "date_iso": re.compile(r"^\d{4}-\d{2}-\d{2}$"),
    "datetime_iso": re.compile(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(:\d{2})?"),
    "postal_code_fr": re.compile(r"^\d{5}$"),
    "uuid": re.compile(
        r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-"
        r"[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
    ),
    "url": re.compile(r"^https?://", re.IGNORECASE),
    "boolean_like": re.compile(r"^(true|false|yes|no|0|1)$", re.IGNORECASE),
}


@dataclass
class ColumnProfile:
    name: str
    dtype_pandas: str
    dtype_inferred: str = "unknown"
    count: int = 0
    null_count: int = 0
    null_rate: float = 0.0
    unique_count: int = 0
    cardinality_ratio: float = 0.0
    min: Optional[float] = None
    max: Optional[float] = None
    mean: Optional[float] = None
    std: Optional[float] = None
    q25: Optional[float] = None
    q50: Optional[float] = None
    q75: Optional[float] = None
    min_length: Optional[int] = None
    max_length: Optional[int] = None
    avg_length: Optional[float] = None
    pattern_name: Optional[str] = None
    pattern_confidence: float = 0.0
    top_values: list[tuple[str, int]] = field(default_factory=list)
    quality_score: int = 100
    issues: list[str] = field(default_factory=list)


@dataclass
class DatasetProfile:
    filename: str
    rows: int
    cols: int
    columns: list[ColumnProfile] = field(default_factory=list)
    duplicate_row_count: int = 0
    duplicate_rate: float = 0.0
    memory_mb: float = 0.0
    quality_score: int = 100
    null_cells: int = 0
    total_cells: int = 0

    def column(self, name: str) -> Optional[ColumnProfile]:
        for c in self.columns:
            if c.name == name:
                return c
        return None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _is_null_token(value: Any) -> bool:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return True
    if isinstance(value, str):
        return value.strip().lower() in NULL_TOKENS
    return False


def _null_mask(series: pd.Series) -> pd.Series:
    mask = series.isna()
    if series.dtype == object or pd.api.types.is_string_dtype(series):
        lowered = series.astype("string").str.strip().str.lower()
        mask = mask | lowered.isin(NULL_TOKENS)
    return mask


def _infer_dtype(series: pd.Series, non_null: pd.Series) -> tuple[str, float, str | None]:
    """Infer a logical type.

    Returns (type, parse_rate, issue_hint) where issue_hint is None or one
    of "mixed_types" / "date_parse_fail" for mostly-numeric or mostly-date
    columns whose values partially fail to parse.
    """
    s = non_null.astype(str).str.strip()
    n = len(s)
    if n == 0:
        return "empty", 1.0, None

    def rate(mask: pd.Series) -> float:
        return float(mask.sum()) / n

    bool_rate = rate(s.str.fullmatch(r"(?i)(true|false|yes|no|0|1)"))
    if bool_rate >= 0.95:
        return "bool", bool_rate, None

    int_rate = rate(s.str.fullmatch(r"[+-]?\d+"))
    if int_rate >= 0.95:
        return "int", int_rate, None

    float_rate = rate(s.str.fullmatch(r"[+-]?(\d+[\.,]\d*|\.\d+)([eE][+-]?\d+)?"))
    if float_rate >= 0.95:
        return "float", float_rate, None

    date_like = s.str.contains(r"\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}", regex=True)
    if rate(date_like) >= 0.60:
        parsed = pd.to_datetime(s, errors="coerce", format="mixed")
        d_rate = float(parsed.notna().sum()) / n
        if d_rate >= 0.90:
            return "date", d_rate, None
        # looked like dates but too many fail to parse
        return "string", d_rate, "date_parse_fail"

    # Mostly numeric (>50%) but not clean enough: a mixed column
    if int_rate >= 0.50:
        return "string", int_rate, "mixed_types"
    if float_rate >= 0.50:
        return "string", float_rate, "mixed_types"

    unique_n = int(non_null.nunique())
    if unique_n <= max(20, int(n * 0.05)):
        return "categorical", 1.0, None

    return "string", 1.0, None


def _detect_pattern(series: pd.Series, sample: int = 2000) -> tuple[Optional[str], float]:
    s = series.dropna().astype(str).str.strip()
    if s.empty:
        return None, 0.0
    if len(s) > sample:
        s = s.sample(sample, random_state=42)
    total = len(s)
    best_name, best_count = None, 0
    for name, regex in PATTERNS.items():
        count = int(s.map(lambda x: bool(regex.match(x))).sum())
        if count > best_count:
            best_name, best_count = name, count
    confidence = best_count / total
    if confidence < 0.80:
        return None, round(confidence, 3)
    return best_name, round(confidence, 3)


def _score_quality(col: ColumnProfile, non_null: pd.Series) -> int:
    """Score a column 0-100; 100 = clean, each issue removes points."""
    score = 100

    if col.null_rate > 0:
        score -= int(round(60 * col.null_rate))

    if "mixed_types" in col.issues:
        score -= 15
    if "date_parse_fail" in col.issues:
        score -= 15
    if "constant" in col.issues:
        score -= 25
    if "whitespace" in col.issues:
        score -= 10
    if "case_dupes" in col.issues:
        score -= 5

    return max(0, min(100, score))


def profile_column(series: pd.Series) -> ColumnProfile:
    name = str(series.name)
    col = ColumnProfile(name=name, dtype_pandas=str(series.dtype))

    null_mask = _null_mask(series)
    non_null = series[~null_mask]

    col.count = int(len(series))
    col.null_count = int(null_mask.sum())
    col.null_rate = round(float(null_mask.mean()), 4) if len(series) else 0.0
    col.unique_count = int(non_null.nunique())
    col.cardinality_ratio = (
        round(col.unique_count / len(non_null), 4) if len(non_null) else 0.0
    )

    inferred, parse_rate, hint = _infer_dtype(series, non_null)
    col.dtype_inferred = inferred
    if inferred in {"int", "float"} and parse_rate < 0.99:
        col.issues.append("mixed_types")
    if hint:
        col.issues.append(hint)

    sample = non_null.astype(str)
    if len(sample):
        col.min_length = int(sample.str.len().min())
        col.max_length = int(sample.str.len().max())
        col.avg_length = round(float(sample.str.len().mean()), 2)

    # Numeric statistics when the column reads as numeric
    if inferred in {"int", "float"} or pd.api.types.is_numeric_dtype(series):
        num = pd.to_numeric(non_null, errors="coerce")
        if num.notna().any():
            col.min = round(float(num.min()), 4)
            col.max = round(float(num.max()), 4)
            col.mean = round(float(num.mean()), 4)
            col.std = round(float(num.std()), 4)
            col.q25 = round(float(num.quantile(0.25)), 4)
            col.q50 = round(float(num.quantile(0.50)), 4)
            col.q75 = round(float(num.quantile(0.75)), 4)

    # Pattern + top values on string-like content
    if len(non_null):
        col.pattern_name, col.pattern_confidence = _detect_pattern(non_null)
        top = non_null.value_counts().head(5)
        col.top_values = [(str(k), int(v)) for k, v in top.items()]

    # Issue detection
    if len(non_null) > 1 and col.unique_count <= 1:
        col.issues.append("constant")
    if col.dtype_inferred in {"string", "categorical"} and len(non_null):
        stripped = non_null.astype(str)
        ws = float((stripped != stripped.str.strip()).mean())
        if ws > 0.02:
            col.issues.append("whitespace")
        lowered = stripped.str.strip().str.lower()
        if lowered.nunique() < stripped.nunique():
            col.issues.append("case_dupes")
    if col.dtype_inferred == "string":
        if col.cardinality_ratio > 0.90:
            col.issues.append("identifier")
        avg_tokens = col.avg_length or 0
        if avg_tokens > 40:
            col.issues.append("freetext")

    col.quality_score = _score_quality(col, non_null)
    return col


def profile_dataframe(
    df: pd.DataFrame,
    filename: str = "dataset.csv",
) -> DatasetProfile:
    profile = DatasetProfile(
        filename=filename,
        rows=int(len(df)),
        cols=int(len(df.columns)),
        memory_mb=round(df.memory_usage(deep=True).sum() / 1e6, 3),
    )

    for column in df.columns:
        profile.columns.append(profile_column(df[column]))

    profile.total_cells = int(df.size)
    profile.null_cells = sum(c.null_count for c in profile.columns)

    if len(df):
        dup = int(df.duplicated(keep=False).sum())
        profile.duplicate_row_count = dup
        profile.duplicate_rate = round(dup / len(df), 4)

    weights = [max(c.count, 1) for c in profile.columns]
    if weights:
        profile.quality_score = int(
            round(sum(c.quality_score * w for c, w in zip(profile.columns, weights))
                  / sum(weights))
        )

    return profile
