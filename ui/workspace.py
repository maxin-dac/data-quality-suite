"""Data Quality Suite - shared workspace.

The workspace is the glue between the eight tools: any tool can publish a
dataset (or a data contract) to it, and any other tool can load it back.
That is how a full cycle chains together in one session:

    profile -> clean -> contract -> generate synthetic -> merge ->
    diff -> scan privacy risk -> redact

All workspace session keys start with ``ws_`` so the suite router never
wipes them when switching tools.
"""
from __future__ import annotations

import re
from datetime import datetime

import pandas as pd
import streamlit as st

from i18n.catalog import t

WS_KEY = "workspace"


# --------------------------------------------------------------------------
# state helpers
# --------------------------------------------------------------------------
def _ws() -> dict:
    ws = st.session_state.get(WS_KEY)
    if not isinstance(ws, dict):
        ws = {}
        st.session_state[WS_KEY] = ws
    return ws


def _e(value) -> str:
    import html

    return html.escape(str(value))


def _sanitize(name: str) -> str:
    name = re.sub(r"\s+", " ", (name or "").strip())
    name = re.sub(r"[^\w.\- ]+", "_", name)
    return name or "dataset"


def _unique(name: str) -> str:
    ws = _ws()
    if name not in ws:
        return name
    stem, dot, ext = name.rpartition(".")
    base = stem if dot else name
    suffix = f".{ext}" if dot else ""
    i = 2
    while f"{base}-{i}{suffix}" in ws:
        i += 1
    return f"{base}-{i}{suffix}"


def ws_put_df(name: str, df: pd.DataFrame, origin: str) -> str:
    name = _unique(_sanitize(name))
    _ws()[name] = {
        "kind": "dataframe",
        "df": df.copy(),
        "text": None,
        "origin": origin,
        "created": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "rows": int(len(df)),
        "cols": int(len(df.columns)),
    }
    return name


def ws_put_text(name: str, text: str, origin: str, kind: str = "contract") -> str:
    name = _unique(_sanitize(name))
    _ws()[name] = {
        "kind": kind,
        "df": None,
        "text": text,
        "origin": origin,
        "created": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "rows": len(text.splitlines()),
        "cols": 0,
    }
    return name


def ws_names(kind: str | None = None) -> list[str]:
    return [n for n, item in _ws().items() if kind is None or item["kind"] == kind]


def ws_get(name: str) -> dict | None:
    item = _ws().get(name)
    if item is None:
        return None
    item = dict(item)
    item["name"] = name
    if item.get("df") is not None:
        item["df"] = item["df"].copy()
    return item


def ws_get_df(name: str) -> pd.DataFrame | None:
    item = _ws().get(name)
    return item["df"].copy() if item and item.get("df") is not None else None


def ws_get_text(name: str) -> str | None:
    item = _ws().get(name)
    return item.get("text") if item else None


def ws_remove(name: str) -> None:
    _ws().pop(name, None)


def ws_clear() -> None:
    st.session_state[WS_KEY] = {}


def _kind_label(kind: str, lang: str) -> str:
    return t("ws_kind_data" if kind == "dataframe" else "ws_kind_contract", lang)


def _shape_label(item: dict, lang: str) -> str:
    if item["kind"] == "dataframe":
        return f"{item['rows']} × {item['cols']}"
    return _kind_label(item["kind"], lang)


# --------------------------------------------------------------------------
# suite chrome panels
# --------------------------------------------------------------------------
def render_sidebar_panel() -> None:
    lang = st.session_state.get("lang", "en")
    items = _ws()
    st.markdown(
        f'<div class="suite-side-phase ws-side-title">{_e(t("ws_title", lang))}'
        f'<small>{len(items)}</small></div>',
        unsafe_allow_html=True,
    )
    if not items:
        st.markdown(
            f'<div class="ws-side-empty">{_e(t("ws_empty_side", lang))}</div>',
            unsafe_allow_html=True,
        )
        return
    for name, item in items.items():
        st.markdown(
            f'<div class="ws-side-item"><span title="{_e(item["origin"])}">'
            f"{_e(name)}</span><small>{_e(_shape_label(item, lang))}</small></div>",
            unsafe_allow_html=True,
        )


def render_hub_panel() -> None:
    lang = st.session_state.get("lang", "fr")
    items = _ws()
    st.markdown(
        f'<div class="sec-h">{_e(t("ws_title", lang))} · {len(items)}</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="ws-hub-hint">{_e(t("hub_ws_hint", lang))}</div>',
        unsafe_allow_html=True,
    )
    if not items:
        st.markdown(
            f'<div class="note">{_e(t("ws_empty", lang))}</div>',
            unsafe_allow_html=True,
        )
        return
    rows = [
        {
            t("col_name", lang): name,
            t("col_kind", lang): _kind_label(item["kind"], lang),
            t("col_size", lang): _shape_label(item, lang),
            t("col_origin", lang): item["origin"],
            t("col_added", lang): item["created"],
        }
        for name, item in items.items()
    ]
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
    c1, c2 = st.columns(2)
    with c1:
        names = list(items.keys())
        # drop a stale selection (item removed or workspace cleared meanwhile)
        if st.session_state.get("ws_hub_pick") not in names:
            st.session_state["ws_hub_pick"] = names[0]
        pick = st.selectbox(
            t("ws_pick_remove", lang),
            names,
            key="ws_hub_pick",
            label_visibility="collapsed",
        )
        if st.button(t("ws_remove", lang), key="ws_hub_remove", width="stretch"):
            ws_remove(pick)
            st.rerun()
    with c2:
        if st.button(t("ws_clear", lang), key="ws_hub_clear", width="stretch"):
            ws_clear()
            st.rerun()


# --------------------------------------------------------------------------
# tool-side bridge widgets
# --------------------------------------------------------------------------
def render_import_source(
    on_pick,
    key_suffix: str = "",
    kind: str = "dataframe",
    label: str | None = None,
) -> None:
    """Expander offering workspace items as an alternative to file upload."""
    lang = st.session_state.get("lang", "en")
    names = ws_names(kind)
    if not names:
        return
    with st.expander(label or t("ws_load", lang), expanded=False):
        sel = st.selectbox(t("ws_select", lang), names, key=f"ws_pick_{key_suffix}")
        item = ws_get(sel)
        if item:
            st.caption(
                f"{_shape_label(item, lang)} · "
                f"{t('col_origin', lang)}: {item['origin']} · {item['created']}"
            )
        if st.button(
            t("ws_use", lang),
            key=f"ws_use_{key_suffix}",
            type="primary",
            width="stretch",
        ):
            on_pick(item)
            st.rerun()


def render_export(
    origin: str,
    key_suffix: str,
    df: pd.DataFrame | None = None,
    text: str | None = None,
    df_factory=None,
    default_name: str = "dataset.csv",
    kind: str = "contract",
    label: str | None = None,
) -> None:
    """Expander saving a result (dataset or contract) into the workspace."""
    if df is None and text is None and df_factory is None:
        return
    lang = st.session_state.get("lang", "en")
    with st.expander(label or t("ws_save", lang), expanded=False):
        name = st.text_input(
            t("ws_save_name", lang),
            value=default_name,
            key=f"ws_name_{key_suffix}",
        )
        if st.button(
            t("ws_save", lang),
            key=f"ws_save_{key_suffix}",
            type="primary",
            width="stretch",
        ):
            if df is not None:
                saved = ws_put_df(name or default_name, df, origin)
            elif df_factory is not None:
                saved = ws_put_df(name or default_name, df_factory(), origin)
            else:
                saved = ws_put_text(name or default_name, text or "", origin, kind=kind)
            # the suite sidebar (workspace panel) is drawn before the tool
            # content: rerun so it immediately reflects the new item
            st.toast(t("ws_saved", lang, name=saved))
            st.rerun()
