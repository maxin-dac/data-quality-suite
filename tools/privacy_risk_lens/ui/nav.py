from __future__ import annotations

import streamlit as st

from tools.privacy_risk_lens.i18n.catalog import t
from ui.nav import render_tool_header

TOOL_ID = "privacy_risk_lens"
STATE_KEY = "page"

NAV_ITEMS = [
    ("home", "nav.home"),
    ("import", "nav.import"),
    ("overview", "nav.overview"),
    ("detection", "nav.detection"),
    ("risk", "nav.risk"),
    ("report", "nav.report"),
]


def render_topbar(version: str) -> str:
    """Suite-consistent tool header + view tabs.

    ``version`` is ignored on purpose: the suite never displays tool versions.
    """
    lang = st.session_state.get("lang", "fr")
    views = [(key, t(label_key, lang)) for key, label_key in NAV_ITEMS]
    return render_tool_header(TOOL_ID, views, state_key=STATE_KEY)
