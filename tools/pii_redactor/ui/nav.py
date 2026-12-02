from __future__ import annotations

import streamlit as st

from tools.pii_redactor.i18n.catalog import t
from ui.nav import render_tool_header

TOOL_ID = "pii_redactor"
STATE_KEY = "nav_view"

NAV_ITEMS = [
    ("home", "nav_home"),
    ("import", "nav_import"),
    ("detect", "nav_detect"),
    ("plan", "nav_plan"),
    ("result", "nav_result"),
    ("export", "nav_export"),
]


def render_topbar(version: str) -> str:
    """Suite-consistent tool header + view tabs.

    ``version`` is ignored on purpose: the suite never displays tool versions.
    """
    lang = st.session_state.get("lang", "fr")
    views = [(key, t(label_key, lang)) for key, label_key in NAV_ITEMS]
    return render_tool_header(TOOL_ID, views, state_key=STATE_KEY)
