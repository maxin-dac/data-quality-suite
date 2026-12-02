"""Merge Validator - UI components (suite base + key/join renders)."""
from __future__ import annotations

import html
from typing import Any, Iterable

import pandas as pd
import streamlit as st

from tools.merge_validator.i18n.catalog import t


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


# ---------------------------------------------------------------- app-specific

def render_key_analysis(keys, lang: str) -> None:
    kv_grid(
        [
            (t("ka_relation", lang), keys.relation),
            (t("ka_unique", lang), f"{keys.left_unique} / {keys.right_unique}"),
            (t("ka_matchrate", lang),
             f"{keys.match_rate_left:.1%} / {keys.match_rate_right:.1%}"),
            (t("ka_jaccard", lang), f"{keys.jaccard:.3f}"),
            (t("ka_orphans", lang),
             f"{keys.orphan_left_rows} / {keys.orphan_right_rows}"),
        ]
    )
    if keys.sample_left_only:
        section(t("ka_leftonly", lang))
        chips = "".join(f'<span class="dds-chip">{esc(v)}</span>'
                        for v in keys.sample_left_only)
        card(f'<div style="display:flex;gap:.4rem;flex-wrap:wrap">{chips}</div>')
    if keys.sample_right_only:
        section(t("ka_rightonly", lang))
        chips = "".join(f'<span class="dds-chip">{esc(v)}</span>'
                        for v in keys.sample_right_only)
        card(f'<div style="display:flex;gap:.4rem;flex-wrap:wrap">{chips}</div>')


def render_compat(compat, lang: str) -> None:
    kv_grid(
        [
            (t("kc_types", lang),
             f"{compat.left_column}: {compat.left_type}"),
            ("", f"{compat.right_column}: {compat.right_type}"),
            (t("kc_level", lang), compat.level),
        ]
    )
    if compat.message:
        warn_box(compat.message)
    if compat.case_variants:
        warn_box(t("kc_case_variants", lang, n=compat.case_variants))
    if compat.space_variants:
        warn_box(t("kc_space_variants", lang, n=compat.space_variants))


def render_join_result(result, lang: str) -> None:
    kv_grid(
        [
            (t("jr_how", lang), result.how),
            (t("jr_rows_out", lang), result.rows_out),
            (t("jr_inflation", lang), f"x{result.inflation:.2f}"),
            (t("jr_dupmatches", lang), result.duplicated_left_rows),
        ]
    )
    if result.null_leaks:
        section(t("jr_nullleaks", lang))
        rows = [
            {"column": col, "leak": f"+{leak:.1%}"}
            for col, leak in sorted(result.null_leaks.items(),
                                     key=lambda kv: -kv[1])
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    if result.collided_columns:
        section(t("jr_collisions", lang))
        chips = "".join(f'<span class="dds-chip">{esc(c)}</span>'
                        for c in result.collided_columns)
        card(f'<div style="display:flex;gap:.4rem;flex-wrap:wrap">{chips}</div>')


def render_suggestions(suggestions, lang: str) -> None:
    rows = [
        {
            "column": s["column"],
            "match L": f"{s['match_rate_left']:.1%}",
            "match R": f"{s['match_rate_right']:.1%}",
            "unique L": s["left_unique"],
            "unique R": s["right_unique"],
            "relation": s["relation"],
        }
        for s in suggestions
    ]
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
