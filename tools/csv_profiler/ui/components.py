"""CSV Profiler - UI components (suite base + profile renders)."""
from __future__ import annotations

import html
from typing import Any, Iterable

import pandas as pd
import streamlit as st

from tools.csv_profiler.i18n.catalog import t


_WARN_SVG = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M12 3l9 16H3z"/><path d="M12 10v4"/><path d="M12 17l.01 0"/></svg>'
)

_OK_SVG = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M5 12l4 4 10-10"/></svg>'
)


def esc(value: Any) -> str:
    return html.escape(str(value))


def page_header(title: str, subtitle: str = "") -> None:
    st.markdown(
        f'<div class="pg-h"><h1>{esc(title)}</h1><p>{esc(subtitle)}</p></div>',
        unsafe_allow_html=True,
    )


def section(title: str) -> None:
    st.markdown(f'<div class="sec-h">{esc(title)}</div>', unsafe_allow_html=True)


def card(inner_html: str) -> None:
    st.markdown(f'<div class="card">{inner_html}</div>', unsafe_allow_html=True)


def kv_grid(items: Iterable[tuple[str, Any]]) -> None:
    cells = "".join(
        f'<div class="kvcell"><div class="k">{esc(k)}</div><div class="v">{esc(v)}</div></div>'
        for k, v in items
    )
    st.markdown(f'<div class="kvgrid">{cells}</div>', unsafe_allow_html=True)


def warn_box(message: str) -> None:
    st.markdown(
        f'<div class="warnbox">{_WARN_SVG}<span>{esc(message)}</span></div>',
        unsafe_allow_html=True,
    )


def ok_box(message: str) -> None:
    st.markdown(
        f'<div class="okbox">{_OK_SVG}<span>{esc(message)}</span></div>',
        unsafe_allow_html=True,
    )


def info_box(message: str) -> None:
    st.markdown(
        f'<div class="infobox"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/></svg><span>{esc(message)}</span></div>',
        unsafe_allow_html=True,
    )


def err_box(message: str) -> None:
    st.markdown(
        f'<div class="errbox"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/></svg><span>{esc(message)}</span></div>',
        unsafe_allow_html=True,
    )


def md_bold_to_html(text: str) -> str:
    out = esc(text)
    return out.replace("**", "<b>").replace("__", "<b>")


# ---------------------------------------------------------------- app-specific

def profile_to_dataframe(profile) -> pd.DataFrame:
    rows = []
    for c in profile.columns:
        stats = ""
        if c.min is not None:
            stats = f"[{c.min:g} .. {c.max:g}] moy {c.mean:g}"
        rows.append(
            {
                "column": c.name,
                "type": c.dtype_inferred,
                "nulls": f"{c.null_count} ({c.null_rate:.1%})",
                "unique": c.unique_count,
                "stats": stats,
                "pattern": c.pattern_name or "-",
                "quality": f"{c.quality_score}/100",
                "issues": ", ".join(c.issues) or "-",
            }
        )
    return pd.DataFrame(rows)


def render_profile_table(profile) -> None:
    st.dataframe(profile_to_dataframe(profile), use_container_width=True, hide_index=True)


def render_column_detail(col, lang: str) -> None:
    items = [
        (t("col_type", lang), f"{col.dtype_inferred} ({col.dtype_pandas})"),
        (t("col_nulls", lang), f"{col.null_count} ({col.null_rate:.1%})"),
        (t("col_unique", lang), f"{col.unique_count} ({col.cardinality_ratio:.1%})"),
        (t("col_quality", lang), f"{col.quality_score}/100"),
    ]
    if col.min is not None:
        items += [
            ("min / max", f"{col.min:g} / {col.max:g}"),
            ("mean / std", f"{col.mean:g} / {col.std:g}"),
            ("q25 / q50 / q75", f"{col.q25:g} / {col.q50:g} / {col.q75:g}"),
        ]
    if col.min_length is not None:
        items.append(("length", f"{col.min_length} .. {col.max_length} (avg {col.avg_length:g})"))
    if col.pattern_name:
        items.append((t("col_pattern", lang), f"{col.pattern_name} ({col.pattern_confidence:.0%})"))
    kv_grid(items)

    if col.top_values:
        section(t("col_topvalues", lang))
        rows = [{"value": v, "count": n, "share": f"{n / max(col.count, 1):.1%}"}
                for v, n in col.top_values]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    if col.issues:
        section(t("col_issues", lang))
        chips = "".join(f'<span class="dds-chip">{esc(i)}</span>' for i in col.issues)
        card(f'<div style="display:flex;gap:.4rem;flex-wrap:wrap">{chips}</div>')


_SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2, "info": 3}


def render_recommendation(rec, lang: str) -> None:
    message = t(f"rec_{rec.code}", lang, **{k: v for k, v in rec.params.items()})
    tool_html = (
        f'<span class="dds-chip dds-chip-category">{esc(rec.tool)}</span>' if rec.tool else ""
    )
    cols_html = ""
    if rec.columns:
        shown = ", ".join(rec.columns[:6]) + ("..." if len(rec.columns) > 6 else "")
        cols_html = f'<div style="margin-top:.45rem;font-size:.82rem;color:#64748b">{esc(shown)}</div>'
    st.markdown(
        f'<div class="dds-finding severity-{esc(rec.severity)}">'
        f'<div class="dds-finding-header"><div class="dds-finding-title">'
        f'<span class="dds-badge badge-{esc(rec.severity)}">{esc(rec.severity)}</span>'
        f'<h3 class="dds-finding-heading">{esc(message)}</h3></div>{tool_html}</div>'
        f"{cols_html}</div>",
        unsafe_allow_html=True,
    )
