from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

import streamlit as st

from tools.datadiff_storyteller.i18n.catalog import t
from tools.datadiff_storyteller.ui.nav import render_topbar
from ui.theme import load_css
from tools.datadiff_storyteller.views import (
    anomalies,
    distributions,
    home,
    overview,
    quality,
    report,
    schema,
    upload,
)

ROOT = Path(__file__).resolve().parent
VERSION_PATH = ROOT / "VERSION"

# Suite-aligned favicon: indigo #4f46e5 rounded square + white database/arrow glyph
_FAV_BODY = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'>"
    "<rect width='24' height='24' rx='6' fill='#4f46e5'/>"
    "<g fill='none' stroke='#ffffff' stroke-width='1.8' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<ellipse cx='9' cy='6' rx='5' ry='2'/>"
    "<path d='M4 6v12c0 1.1 2.24 2 5 2s5-.9 5-2V6'/>"
    "<path d='M4 12c0 1.1 2.24 2 5 2s5-.9 5-2'/>"
    "<path d='M16 9l4 3-4 3'/>"
    "<path d='M20 12h-6'/>"
    "</g></svg>"
)
FAVICON = "data:image/svg+xml," + quote(_FAV_BODY, safe="")


def _read_version() -> str:
    try:
        value = VERSION_PATH.read_text(encoding="utf-8").strip()
        return value or "0.0.0"
    except Exception:
        return "0.0.0"


VERSION = _read_version()


def init_state() -> None:
    st.session_state.setdefault("lang", "fr")
    st.session_state.setdefault("active_view", "page_home")


ROUTES = {
    "page_home": home.render,
    "page_upload": upload.render,
    "page_overview": overview.render,
    "page_schema": schema.render,
    "page_quality": quality.render,
    "page_distributions": distributions.render,
    "page_anomalies": anomalies.render,
    "page_report": report.render,
}


def render() -> None:
    init_state()
    lang = st.session_state.get("lang", "fr")
    previous = st.session_state.get("_dds_lang_prev")
    if previous is not None and previous != lang:
        # the language was switched globally in the suite sidebar:
        # rebuild the analysis so the narrative follows the new language
        from tools.datadiff_storyteller.core.analysis import has_inputs, run_analysis

        if has_inputs():
            try:
                run_analysis(lang)
            except Exception:
                pass
    st.session_state["_dds_lang_prev"] = lang
    load_css()
    view = render_topbar(VERSION)
    ROUTES[view]()
