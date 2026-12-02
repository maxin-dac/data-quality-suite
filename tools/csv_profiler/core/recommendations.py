"""CSV Profiler - recommendations routing to the rest of the Data Suite.

The profiler is the entry point of the suite: its findings point the user to
the right tool for the next step. Each recommendation carries a severity, the
target suite tool (if any), the columns involved and format parameters; the
UI translates codes with i18n keys ``rec_<code>``.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

from .profiler import DatasetProfile


@dataclass
class Recommendation:
    code: str
    severity: str  # high | medium | low | info
    tool: str | None  # suite tool slug or None
    columns: list[str]
    params: dict[str, str | float | int]

    def to_dict(self):
        return asdict(self)


def build_recommendations(profile: DatasetProfile) -> list[Recommendation]:
    recs: list[Recommendation] = []

    # --- Row-level issues -> csv-cleaner -------------------------------
    if profile.duplicate_row_count > 0:
        recs.append(
            Recommendation(
                code="duplicates",
                severity="medium" if profile.duplicate_rate < 0.10 else "high",
                tool="csv-cleaner",
                columns=[],
                params={"count": profile.duplicate_row_count,
                        "rate": profile.duplicate_rate},
            )
        )

    # --- Column-level issues -> csv-cleaner / privacy-risk-lens --------
    mixed = [c.name for c in profile.columns if "mixed_types" in c.issues]
    if mixed:
        recs.append(
            Recommendation("mixed_types", "high", "csv-cleaner", mixed[:12], {"n": len(mixed)})
        )

    date_fail = [c.name for c in profile.columns if "date_parse_fail" in c.issues]
    if date_fail:
        recs.append(
            Recommendation("date_parse_fail", "high", "csv-cleaner", date_fail[:12], {"n": len(date_fail)})
        )

    nulls = [c for c in profile.columns if c.null_rate > 0.20]
    if nulls:
        recs.append(
            Recommendation(
                "nulls", "medium", "csv-cleaner",
                [c.name for c in nulls][:12],
                {"n": len(nulls), "rate": max(c.null_rate for c in nulls)},
            )
        )

    whitespace = [c.name for c in profile.columns if "whitespace" in c.issues]
    if whitespace:
        recs.append(
            Recommendation("whitespace", "medium", "csv-cleaner", whitespace[:12], {"n": len(whitespace)})
        )

    case_dupes = [c.name for c in profile.columns if "case_dupes" in c.issues]
    if case_dupes:
        recs.append(
            Recommendation("case_dupes", "low", "csv-cleaner", case_dupes[:12], {"n": len(case_dupes)})
        )

    constant = [c.name for c in profile.columns if "constant" in c.issues]
    if constant:
        recs.append(
            Recommendation("constant", "low", None, constant[:12], {"n": len(constant)})
        )

    # --- Privacy routing -> privacy-risk-lens --------------------------
    pii_patterns = {"email", "phone_e164", "postal_code_fr", "uuid"}
    pii_cols = [
        c.name
        for c in profile.columns
        if c.pattern_name in pii_patterns or "identifier" in c.issues
    ]
    if pii_cols:
        recs.append(
            Recommendation(
                "pii", "high", "privacy-risk-lens", pii_cols[:12], {"n": len(pii_cols)}
            )
        )

    # --- Governance routing -> data-contract-studio --------------------
    if profile.quality_score >= 80 and not mixed and not date_fail:
        recs.append(
            Recommendation("contract_ok", "info", "data-contract-studio", [], {})
        )
    else:
        recs.append(
            Recommendation("contract_fix", "low", "data-contract-studio", [], {})
        )

    severity_rank = {"high": 0, "medium": 1, "low": 2, "info": 3}
    recs.sort(key=lambda r: severity_rank.get(r.severity, 9))
    return recs
