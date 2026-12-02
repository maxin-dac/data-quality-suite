"""Merge Validator - join key type compatibility.

Infers a logical type on both sides of a candidate key pair and checks:

- type compatibility (int x int ok, int x float tolerable, str x numeric
  a normalization blocker, ...)
- case / whitespace variants that would silently break the join
  (' x' vs 'x', 'Paris' vs 'paris')
- parse mismatches (numeric-looking strings that would not match ints)
"""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from typing import Any

import pandas as pd


@dataclass
class KeyCompat:
    left_column: str
    right_column: str
    left_type: str
    right_type: str
    level: str  # ok | warn | error
    message: str
    case_variants: int = 0
    space_variants: int = 0


def infer_key_type(series: pd.Series) -> str:
    s = series.dropna()
    if s.empty:
        return "empty"
    if pd.api.types.is_bool_dtype(s):
        return "bool"
    # native dtypes first: keep the int/float distinction, integral floats
    # are still floats ("1.0" is not "1" on a raw join)
    if pd.api.types.is_integer_dtype(s):
        return "int"
    if pd.api.types.is_float_dtype(s):
        return "float"
    nums = pd.to_numeric(s, errors="coerce")
    if nums.notna().all():
        return "float" if pd.api.types.is_float_dtype(nums) else "int"
    parsed = pd.to_datetime(s, errors="coerce", format="mixed")
    if parsed.notna().all():
        return "date"
    lowered = s.astype(str).str.strip().str.lower()
    if lowered.isin({"true", "false"}).all():
        return "bool"
    return "string"


_TYPE_COMPAT: dict[tuple[str, str], tuple[str, str]] = {
    ("int", "int"): ("ok", ""),
    ("float", "float"): ("ok", ""),
    ("string", "string"): ("ok", ""),
    ("date", "date"): ("ok", ""),
    ("bool", "bool"): ("ok", ""),
    ("int", "float"): ("warn", "int x float: values like 1 vs 1.0 only match after numeric normalization"),
    ("float", "int"): ("warn", "float x int: values like 1.0 vs 1 only match after numeric normalization"),
    ("date", "string"): ("warn", "date on the left, string on the right: formats may differ"),
    ("string", "date"): ("warn", "string on the left, date on the right: formats may differ"),
}


def _type_compat(left_type: str, right_type: str) -> tuple[str, str]:
    if (left_type, right_type) in _TYPE_COMPAT:
        return _TYPE_COMPAT[(left_type, right_type)]
    return (
        "error",
        f"{left_type} x {right_type}: keys must be normalized to the same type "
        f"before joining",
    )


def _variant_counts(left: pd.Series, right: pd.Series) -> tuple[int, int]:
    """Count silent-break candidates on both sides:

    - case variants: values that would only match after strip().lower()
      ("Paris" vs "paris")
    - space variants: values that would only match after strip()
      (" x" vs "x")
    """
    a_set = set(left.dropna().astype(str))
    b_set = set(right.dropna().astype(str))
    if not a_set or not b_set:
        return 0, 0

    a_norm = {v.strip().lower() for v in a_set}
    b_norm = {v.strip().lower() for v in b_set}
    case_variants = sum(1 for v in a_set if v not in b_set and v.strip().lower() in b_norm)
    case_variants += sum(1 for v in b_set if v not in a_set and v.strip().lower() in a_norm)

    a_strip = {v.strip() for v in a_set}
    b_strip = {v.strip() for v in b_set}
    space_variants = sum(1 for v in a_set if v != v.strip() and v.strip() in b_strip)
    space_variants += sum(1 for v in b_set if v != v.strip() and v.strip() in a_strip)
    return int(case_variants), int(space_variants)


def analyze_key_compat(
    df_a: pd.DataFrame, key_a: str, df_b: pd.DataFrame, key_b: str
) -> KeyCompat:
    left_type = infer_key_type(df_a[key_a])
    right_type = infer_key_type(df_b[key_b])
    level, message = _type_compat(left_type, right_type)

    case_variants, space_variants = 0, 0
    if left_type == "string" and right_type == "string":
        case_variants, space_variants = _variant_counts(df_a[key_a], df_b[key_b])

    return KeyCompat(
        left_column=key_a,
        right_column=key_b,
        left_type=left_type,
        right_type=right_type,
        level=level,
        message=message,
        case_variants=case_variants,
        space_variants=space_variants,
    )


def compat_to_dict(compat: KeyCompat) -> dict[str, Any]:
    return asdict(compat)
