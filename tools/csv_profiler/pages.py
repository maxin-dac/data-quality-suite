from __future__ import annotations

import pathlib
from urllib.parse import quote

import pandas as pd
import streamlit as st

from tools.csv_profiler.core.correlations import find_correlations, pairs_to_dicts
from tools.csv_profiler.core.io import read_csv_bytes
from tools.csv_profiler.core.profiler import DatasetProfile, profile_dataframe
from tools.csv_profiler.core.recommendations import build_recommendations
from tools.csv_profiler.report.exporters import export_report
from tools.csv_profiler.i18n.catalog import t
from tools.csv_profiler.ui.components import (
    card,
    esc,
    kv_grid,
    ok_box,
    page_header,
    render_column_detail,
    render_profile_table,
    render_recommendation,
    section,
    warn_box,
)
from tools.csv_profiler.ui.nav import render_topbar
from ui.theme import load_css
from ui.workspace import render_export, render_import_source


ROOT = pathlib.Path(__file__).resolve().parent
MAX_ROWS = 200_000

_FAV_BODY = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'>"
    "<rect width='24' height='24' rx='6' fill='#4f46e5'/>"
    "<g fill='none' stroke='#ffffff' stroke-width='1.8' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<path d='M4 19v-6'/>"
    "<path d='M9 19V5'/>"
    "<path d='M14 19v-8'/>"
    "<circle cx='17' cy='15.5' r='3.2'/>"
    "<path d='M19.4 17.9l1.8 1.8'/>"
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
    s.setdefault("df", None)
    s.setdefault("filename", None)
    s.setdefault("profile", None)
    s.setdefault("correlations", None)
    s.setdefault("recommendations", None)
    s.setdefault("col_pick", None)
    s.setdefault("_trunc_note", None)
    s.setdefault("_meta", {})


def require_df() -> bool:
    if st.session_state.df is None:
        warn_box(t("err_nofile", st.session_state.lang))
        return False
    return True


def require_profile() -> bool:
    if st.session_state.profile is None:
        warn_box(t("err_noprofile", st.session_state.lang))
        return False
    return True


def _profile_payload() -> dict:
    s = st.session_state
    profile: DatasetProfile = s.profile
    return {
        "filename": profile.filename,
        "rows": profile.rows,
        "cols": profile.cols,
        "duplicate_row_count": profile.duplicate_row_count,
        "duplicate_rate": profile.duplicate_rate,
        "null_cells": profile.null_cells,
        "total_cells": profile.total_cells,
        "memory_mb": profile.memory_mb,
        "quality_score": profile.quality_score,
        "columns": [c.__dict__ for c in profile.columns],
        "correlations": [
            {
                "left": p.left,
                "right": p.right,
                "method": p.method,
                "strength": p.strength,
                "direction": p.direction,
            }
            for p in (s.correlations or [])
        ],
        "recommendations": [r.to_dict() for r in (s.recommendations or [])],
    }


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
        profile = s.profile
        kv_grid(
            [
                (t("st_rows", lang), len(s.df) if s.df is not None else "-"),
                (t("st_cols", lang), len(s.df.columns) if s.df is not None else "-"),
                (t("st_quality", lang), f"{profile.quality_score}/100" if profile else "-"),
                (t("st_dupes", lang), profile.duplicate_row_count if profile else "-"),
            ]
        )

        if s.df is None or profile is None:
            warn_box(t("st_notloaded", lang))
        else:
            ok_box(t("st_ready", lang))


def page_import() -> None:
    lang = st.session_state.lang
    s = st.session_state

    page_header(t("imp_title", lang), t("imp_sub", lang))

    with st.expander(t("imp_ioopts", lang), expanded=False):
        max_rows = st.number_input(
            t("opt_max_rows", lang), min_value=100, max_value=2_000_000,
            value=int(s.get("opt_max_rows", MAX_ROWS)), step=10_000,
            help=t("opt_max_rows_help", lang), key="opt_max_rows",
        )
        sep_map = {
            "sep_auto": "auto", "sep_comma": ",", "sep_semicolon": ";",
            "sep_tab": "\t", "sep_pipe": "|",
        }
        sep_label = st.selectbox(
            t("opt_separator", lang), list(sep_map.keys()), index=0,
            help=t("opt_separator_help", lang), key="opt_sep_label",
        )
        enc_value = st.selectbox(
            t("opt_encoding", lang),
            ["auto", "utf-8", "utf-8-sig", "latin1", "cp1252"], index=0,
            help=t("opt_encoding_help", lang), key="opt_enc",
        )

    up = st.file_uploader(t("imp_upload", lang), type=["csv"], key="uploader")

    if up is not None:
        # re-ingest only when a new file (or new read options) arrives, so an
        # ordinary rerun (e.g. clicking "Profile the dataset") never wipes the
        # derived state below
        upload_id = getattr(up, "file_id", None) or (up.name, up.size)
        full_id = (upload_id, int(max_rows), sep_map[sep_label], enc_value)
        if s.get("_upload_id") != full_id:
            df, truncated, enc, delim = read_csv_bytes(
                up.getvalue(), max_rows=int(max_rows),
                sep=sep_map[sep_label], encoding=enc_value,
            )
            s.df = df
            s.filename = up.name
            s.profile = None
            s.correlations = None
            s.recommendations = None
            s["_trunc_note"] = t("imp_truncated", lang, rows=int(max_rows)) if truncated else None
            s["_meta"] = {"enc": enc, "delim": delim}
            s["_upload_id"] = full_id

    def _ws_load(item):
        s.df = item["df"]
        s.filename = item["name"]
        s.profile = None
        s.correlations = None
        s.recommendations = None
        s["_trunc_note"] = None
        s["_meta"] = {"enc": "-", "delim": ","}

    render_import_source(_ws_load, key_suffix="profiler")

    if s.df is not None:
        meta = s.get("_meta", {})

        section(t("imp_file", lang))
        kv_grid(
            [
                (t("imp_file", lang), s.filename),
                (t("imp_shape", lang), f"{len(s.df)} x {len(s.df.columns)}"),
                ("encoding", meta.get("enc", "-")),
                ("delimiter", repr(meta.get("delim", ","))),
            ]
        )

        if s.get("_trunc_note"):
            warn_box(s["_trunc_note"])

        b1, b2 = st.columns(2)
        with b1:
            if st.button(t("imp_run", lang), type="primary", use_container_width=True):
                profile = profile_dataframe(s.df, filename=s.filename or "dataset.csv")
                s.profile = profile
                s.correlations = find_correlations(s.df, profile.columns)
                s.recommendations = build_recommendations(profile)
                st.rerun()
        with b2:
            if st.button(t("imp_reset", lang), use_container_width=True):
                for key in ("df", "filename", "profile", "correlations", "recommendations", "col_pick"):
                    s[key] = None
                s["_trunc_note"] = None
                s["_upload_id"] = None  # let the attached file re-ingest
                st.rerun()

        if s.profile is not None:
            ok_box(t("imp_profiled", lang))
        else:
            st.markdown(
                f'<div class="note">{esc(t("imp_notyet", lang))}</div>',
                unsafe_allow_html=True,
            )


def page_overview() -> None:
    lang = st.session_state.lang
    s = st.session_state

    page_header(t("ov_title", lang), t("ov_sub", lang))

    if not (require_df() and require_profile()):
        return

    profile: DatasetProfile = s.profile

    kv_grid(
        [
            (t("ov_quality", lang), f"{profile.quality_score}/100"),
            (t("ov_rows", lang), profile.rows),
            (t("ov_cols", lang), profile.cols),
            (t("ov_dupes", lang), f"{profile.duplicate_row_count} ({profile.duplicate_rate:.1%})"),
            (t("ov_nulls", lang), f"{profile.null_cells} / {profile.total_cells}"),
            (t("ov_memory", lang), f"{profile.memory_mb} MB"),
        ]
    )
    st.caption(t("ov_score_help", lang))

    section(t("ov_worst", lang))
    worst = sorted(profile.columns, key=lambda c: c.quality_score)[:8]
    rows = [
        {"column": c.name, "quality": f"{c.quality_score}/100",
         "nulls": f"{c.null_rate:.1%}", "issues": ", ".join(c.issues) or "-"}
        for c in worst
    ]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    section(t("ov_issues", lang))
    issue_counts: dict[str, int] = {}
    for c in profile.columns:
        for issue in c.issues:
            issue_counts[issue] = issue_counts.get(issue, 0) + 1
    if issue_counts:
        rows = [{"issue": k, "columns": v} for k, v in
                sorted(issue_counts.items(), key=lambda kv: -kv[1])]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        ok_box(t("ov_noissues", lang))


def page_columns() -> None:
    lang = st.session_state.lang
    s = st.session_state

    page_header(t("cols_title", lang), t("cols_sub", lang))

    if not (require_df() and require_profile()):
        return

    profile: DatasetProfile = s.profile

    section(t("cols_title", lang))
    render_profile_table(profile)

    section(t("cols_pick", lang))
    names = [c.name for c in profile.columns]
    picked = st.selectbox(t("cols_pick", lang), names, index=0, key="col_pick")
    col = profile.column(picked)
    if col is not None:
        render_column_detail(col, lang)


def page_correlations() -> None:
    lang = st.session_state.lang
    s = st.session_state

    page_header(t("cor_title", lang), t("cor_sub", lang))

    if not (require_df() and require_profile()):
        return

    pairs = s.correlations or []
    if not pairs:
        info = t("cor_none", lang, min=0.6)
        warn_box(info)
        return

    rows = [
        {
            t("cor_col_left", lang): p.left,
            t("cor_col_right", lang): p.right,
            t("cor_method", lang): p.method,
            t("cor_strength", lang): f"{p.strength:.3f}",
            t("cor_direction", lang): p.direction or "-",
        }
        for p in pairs
    ]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def page_recommendations() -> None:
    lang = st.session_state.lang
    s = st.session_state

    page_header(t("rec_title", lang), t("rec_sub", lang))

    if not (require_df() and require_profile()):
        return

    recs = s.recommendations or []
    if not recs:
        ok_box(t("rec_none", lang))
        return

    for rec in recs:
        render_recommendation(rec, lang)


def page_export() -> None:
    lang = st.session_state.lang
    s = st.session_state

    page_header(t("exp_title", lang), t("exp_sub", lang))

    if not require_profile():
        return

    payload = _profile_payload()
    profile_json = export_report(payload, "json")
    report_md = export_report(payload, "markdown")
    report_html = export_report(payload, "html")
    columns_csv = pd.DataFrame(
        [c.__dict__ for c in s.profile.columns]
    ).drop(columns=["top_values"], errors="ignore").to_csv(index=False)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.download_button(
            t("exp_json", lang), data=profile_json.encode("utf-8"),
            file_name="profile.json", mime="application/json", use_container_width=True,
        )
    with c2:
        st.download_button(
            t("exp_md", lang), data=report_md.encode("utf-8"),
            file_name="profiler_report.md", mime="text/markdown", use_container_width=True,
        )
    with c3:
        st.download_button(
            t("exp_html", lang), data=report_html.encode("utf-8"),
            file_name="profiler_report.html", mime="text/html", use_container_width=True,
        )
    with c4:
        st.download_button(
            t("exp_csv", lang), data=columns_csv.encode("utf-8"),
            file_name="profile_columns.csv", mime="text/csv", use_container_width=True,
        )

    render_export(
        "csv-profiler",
        key_suffix="profiler",
        df=s.df,
        default_name=s.filename or "dataset.csv",
    )


ROUTES = {
    "home": page_home,
    "import": page_import,
    "overview": page_overview,
    "columns": page_columns,
    "correlations": page_correlations,
    "recommendations": page_recommendations,
    "export": page_export,
}


def render() -> None:
    init_state()
    load_css()
    view = render_topbar(VERSION)
    ROUTES[view]()
