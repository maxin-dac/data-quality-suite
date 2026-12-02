from __future__ import annotations

import pathlib
from urllib.parse import quote

import pandas as pd
import streamlit as st

from tools.merge_validator.core.io import read_csv_bytes
from tools.merge_validator.core.join_sim import JOIN_TYPES, simulate_join
from tools.merge_validator.core.key_analysis import analyze_keys, suggest_keys
from tools.merge_validator.core.type_compat import analyze_key_compat
from tools.merge_validator.report.exporters import export_report
from tools.merge_validator.i18n.catalog import t
from ui.workspace import render_export, render_import_source
from tools.merge_validator.ui.components import (
    card,
    esc,
    info_box,
    kv_grid,
    ok_box,
    page_header,
    render_compat,
    render_join_result,
    render_key_analysis,
    render_suggestions,
    section,
    warn_box,
)
from tools.merge_validator.ui.nav import render_topbar
from ui.theme import load_css


ROOT = pathlib.Path(__file__).resolve().parent
MAX_ROWS = 200_000

_FAV_BODY = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'>"
    "<rect width='24' height='24' rx='6' fill='#4f46e5'/>"
    "<g fill='none' stroke='#ffffff' stroke-width='1.8' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<circle cx='17.5' cy='17' r='2.6'/>"
    "<circle cx='6.5' cy='6' r='2.6'/>"
    "<path d='M6.5 8.6V12a4 4 0 0 0 4 4h4.3'/>"
    "</g></svg>"
)
FAVICON = "data:image/svg+xml," + quote(_FAV_BODY, safe="")


def _read_version() -> str:
    try:
        return (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return "0.0.0"


VERSION = _read_version()


def init_state() -> None:
    s = st.session_state
    s.setdefault("lang", "en")
    s.setdefault("nav_view", "home")
    s.setdefault("df_a", None)
    s.setdefault("df_b", None)
    s.setdefault("name_a", None)
    s.setdefault("name_b", None)
    s.setdefault("key_a", None)
    s.setdefault("key_b", None)
    s.setdefault("join_result", None)
    s.setdefault("_trunc", [])
    s.setdefault("_meta", {})


def require_two() -> bool:
    if st.session_state.df_a is None or st.session_state.df_b is None:
        warn_box(t("err_twofiles", st.session_state.lang))
        return False
    return True


def require_keys() -> bool:
    if not require_two():
        return False
    if st.session_state.key_a not in st.session_state.df_a.columns or (
        st.session_state.key_b not in st.session_state.df_b.columns
    ):
        warn_box(t("err_nokeys", st.session_state.lang))
        return False
    return True


def _uploader_slot(label: str, slot: str) -> None:
    lang = st.session_state.lang
    s = st.session_state
    up = st.file_uploader(label, type=["csv"], key=f"uploader_{slot}")
    if up is not None:
        # re-ingest only when a NEW file lands in this slot: an ordinary rerun
        # must not wipe the key / join analysis
        upload_id = getattr(up, "file_id", None) or (up.name, up.size)
        if s.get(f"_upload_id_{slot}") != upload_id:
            df, truncated, enc, delim = read_csv_bytes(up.getvalue(), max_rows=MAX_ROWS)
            s[f"df_{slot}"] = df
            s[f"name_{slot}"] = up.name
            s.key_a = None
            s.key_b = None
            s.join_result = None
            if truncated:
                note = t("imp_truncated", lang, rows=MAX_ROWS)
                s["_trunc"] = [note] if slot == "a" else s.get("_trunc", [])
            s.setdefault("_meta", {})[slot] = {"enc": enc, "delim": delim}
            s[f"_upload_id_{slot}"] = upload_id


def page_home() -> None:
    lang = st.session_state.lang
    s = st.session_state

    how_col, status_col = st.columns(2, gap="large")
    with how_col:
        section(t("home_how", lang))
        steps = "".join(
            f"<li>{esc(t(k, lang)).replace('**', '<b>')}</li>"
            for k in ("home_s1", "home_s2", "home_s3")
        )
        card(f"<ol>{steps}</ol>")

    with status_col:
        section(t("home_status", lang))
        relation = "-"
        if s.key_a and s.key_b and s.df_a is not None and s.df_b is not None:
            analysis = analyze_keys(s.df_a, s.key_a, s.df_b, s.key_b)
            relation = analysis.relation
        kv_grid(
            [
                (t("st_left", lang), s.name_a or t("st_missing", lang)),
                (t("st_right", lang), s.name_b or t("st_missing", lang)),
                (t("st_relation", lang), relation),
                (t("st_joined", lang),
                 t("yes", lang) if s.join_result is not None else t("st_missing", lang)),
            ]
        )

        if s.df_a is None or s.df_b is None:
            warn_box(t("st_notloaded", lang))
        else:
            ok_box(t("st_ready", lang))


def page_import() -> None:
    lang = st.session_state.lang
    s = st.session_state

    page_header(t("imp_title", lang), t("imp_sub", lang))

    c1, c2 = st.columns(2)
    with c1:
        section(t("imp_left", lang))
        _uploader_slot(t("imp_upload", lang), "a")

        def _ws_load_a(item):
            s.df_a = item["df"]
            s.name_a = item["name"]
            s.key_a = None
            s.key_b = None
            s.join_result = None

        render_import_source(_ws_load_a, key_suffix="merge_a")

        if s.df_a is not None:
            kv_grid(
                [
                    (t("imp_file", lang), s.name_a),
                    (t("imp_shape", lang),
                     f"{len(s.df_a)} x {len(s.df_a.columns)}"),
                ]
            )
    with c2:
        section(t("imp_right", lang))
        _uploader_slot(t("imp_upload", lang), "b")

        def _ws_load_b(item):
            s.df_b = item["df"]
            s.name_b = item["name"]
            s.key_a = None
            s.key_b = None
            s.join_result = None

        render_import_source(_ws_load_b, key_suffix="merge_b")

        if s.df_b is not None:
            kv_grid(
                [
                    (t("imp_file", lang), s.name_b),
                    (t("imp_shape", lang),
                     f"{len(s.df_b)} x {len(s.df_b.columns)}"),
                ]
            )

    for note in s.get("_trunc", []):
        warn_box(note)

    if s.df_a is not None and s.df_b is not None:
        if st.button(t("imp_reset", lang), use_container_width=True):
            for key in ("df_a", "df_b", "name_a", "name_b", "key_a", "key_b",
                        "join_result", "_trunc", "_meta"):
                s[key] = [] if key in ("_trunc", "_meta") else None
            s["_upload_id_a"] = None  # let attached files re-ingest
            s["_upload_id_b"] = None
            st.rerun()


def page_keys() -> None:
    lang = st.session_state.lang
    s = st.session_state

    page_header(t("keys_title", lang), t("keys_sub", lang))

    if not require_two():
        return

    section(t("keys_suggestions", lang))
    suggestions = suggest_keys(s.df_a, s.df_b)
    if suggestions:
        render_suggestions(suggestions, lang)
        if st.button(t("keys_suggestions", lang), key="use_first"):
            s.key_a = suggestions[0]["column"]
            s.key_b = suggestions[0]["column"]
            s.join_result = None
            st.rerun()
    else:
        info_box(t("keys_nosuggest", lang))

    c1, c2 = st.columns(2)
    with c1:
        key_a = st.selectbox(
            t("keys_left", lang),
            list(s.df_a.columns),
            index=list(s.df_a.columns).index(s.key_a)
            if s.key_a in s.df_a.columns else 0,
            key="key_a_pick",
        )
    with c2:
        key_b = st.selectbox(
            t("keys_right", lang),
            list(s.df_b.columns),
            index=list(s.df_b.columns).index(s.key_b)
            if s.key_b in s.df_b.columns else 0,
            key="key_b_pick",
        )
    s.key_a, s.key_b = key_a, key_b

    section(t("keys_compat", lang))
    compat = analyze_key_compat(s.df_a, s.key_a, s.df_b, s.key_b)
    render_compat(compat, lang)


def page_analysis() -> None:
    lang = st.session_state.lang
    s = st.session_state

    page_header(t("ka_title", lang), t("ka_sub", lang))

    if not require_keys():
        return

    analysis = analyze_keys(s.df_a, s.key_a, s.df_b, s.key_b)
    render_key_analysis(analysis, lang)


def page_join() -> None:
    lang = st.session_state.lang
    s = st.session_state

    page_header(t("join_title", lang), t("join_sub", lang))

    if not require_keys():
        return

    c1, c2 = st.columns([1, 3])
    with c1:
        how = st.selectbox(
            t("join_how", lang),
            list(JOIN_TYPES),
            index=0,
            key="join_how_pick",
        )

    if st.button(t("join_run", lang), type="primary", use_container_width=True):
        s.join_result = simulate_join(s.df_a, s.key_a, s.df_b, s.key_b, how=how)
        st.rerun()

    if s.join_result is None:
        return

    render_join_result(s.join_result, lang)

    section(t("jr_preview", lang))
    if s.join_result.preview is not None:
        st.dataframe(s.join_result.preview, use_container_width=True, hide_index=True)


def page_export() -> None:
    lang = st.session_state.lang
    s = st.session_state

    page_header(t("exp_title", lang), t("exp_sub", lang))

    if not require_keys():
        return

    analysis = analyze_keys(s.df_a, s.key_a, s.df_b, s.key_b)
    compat = analyze_key_compat(s.df_a, s.key_a, s.df_b, s.key_b)

    payload = {
        "left_name": s.name_a,
        "right_name": s.name_b,
        "left_rows": len(s.df_a),
        "left_cols": len(s.df_a.columns),
        "right_rows": len(s.df_b),
        "right_cols": len(s.df_b.columns),
        "left_key": s.key_a,
        "right_key": s.key_b,
        "keys": analysis.to_dict(),
        "compat": compat.__dict__,
        "join": s.join_result.to_dict() if s.join_result else None,
    }

    report_json = export_report(payload, "json")
    report_md = export_report(payload, "markdown")
    report_html = export_report(payload, "html")

    c1, c2, c3 = st.columns(3)
    with c1:
        st.download_button(
            t("exp_json", lang), data=report_json.encode("utf-8"),
            file_name="merge_report.json", mime="application/json", use_container_width=True,
        )
    with c2:
        st.download_button(
            t("exp_md", lang), data=report_md.encode("utf-8"),
            file_name="merge_report.md", mime="text/markdown", use_container_width=True,
        )
    with c3:
        st.download_button(
            t("exp_html", lang), data=report_html.encode("utf-8"),
            file_name="merge_report.html", mime="text/html", use_container_width=True,
        )

    if s.join_result is not None and s.join_result.preview is not None:
        st.download_button(
            t("exp_joincsv", lang),
            data=s.join_result.preview.to_csv(index=False).encode("utf-8"),
            file_name="join_preview.csv", mime="text/csv", use_container_width=True,
        )

    if s.join_result is not None:
        render_export(
            "merge-validator",
            key_suffix="merge",
            df_factory=lambda: simulate_join(
                s.df_a, s.key_a, s.df_b, s.key_b,
                how=s.join_result.how, preview_rows=None,
            ).preview,
            default_name="joined.csv",
        )


ROUTES = {
    "home": page_home,
    "import": page_import,
    "keys": page_keys,
    "analysis": page_analysis,
    "join": page_join,
    "export": page_export,
}


def render() -> None:
    init_state()
    load_css()
    view = render_topbar(VERSION)
    ROUTES[view]()
