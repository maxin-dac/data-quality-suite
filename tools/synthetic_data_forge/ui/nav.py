from __future__ import annotations

import streamlit as st

from tools.synthetic_data_forge.i18n.catalog import t
from ui.nav import render_tool_header

TOOL_ID = "synthetic_data_forge"
STATE_KEY = "nav_view"

NAV_ITEMS = [
    ("home", "nav_home"),
    ("contract", "nav_contract"),
    ("configure", "nav_configure"),
    ("generate", "nav_generate"),
    ("validate", "nav_validate"),
    ("export", "nav_export"),
]


def render_topbar(version: str) -> str:
    """Suite-consistent tool header + view tabs.

    ``version`` is ignored on purpose: the suite never displays tool versions.
    """
    lang = st.session_state.get("lang", "fr")
    views = [(key, t(label_key, lang)) for key, label_key in NAV_ITEMS]
    return render_tool_header(TOOL_ID, views, state_key=STATE_KEY)
