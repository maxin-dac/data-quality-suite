from __future__ import annotations

import streamlit as st

from tools.csv_profiler.i18n.catalog import t
from ui.nav import render_tool_header

TOOL_ID = "csv_profiler"
STATE_KEY = "nav_view"

NAV_ITEMS = [
    ("home", "nav_home"),
    ("import", "nav_import"),
    ("overview", "nav_overview"),
    ("columns", "nav_columns"),
    ("correlations", "nav_correlations"),
    ("recommendations", "nav_recommendations"),
    ("export", "nav_export"),
]


def render_topbar(version: str) -> str:
    """Suite-consistent tool header + view tabs.

    ``version`` is ignored on purpose: the suite never displays tool versions.
    """
    lang = st.session_state.get("lang", "fr")
    views = [(key, t(label_key, lang)) for key, label_key in NAV_ITEMS]
    return render_tool_header(TOOL_ID, views, state_key=STATE_KEY)
