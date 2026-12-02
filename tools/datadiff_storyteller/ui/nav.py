from __future__ import annotations

import streamlit as st

from tools.datadiff_storyteller.i18n.catalog import t
from ui.nav import render_tool_header

TOOL_ID = "datadiff_storyteller"
STATE_KEY = "active_view"

NAV_VIEWS = [
    "page_home",
    "page_upload",
    "page_overview",
    "page_schema",
    "page_quality",
    "page_distributions",
    "page_anomalies",
    "page_report",
]


def render_topbar(version: str) -> str:
    """Suite-consistent tool header + view tabs.

    ``version`` is ignored on purpose: the suite never displays tool versions.
    """
    lang = st.session_state.get("lang", "fr")
    views = [(key, t(key, lang=lang)) for key in NAV_VIEWS]
    return render_tool_header(TOOL_ID, views, state_key=STATE_KEY)
