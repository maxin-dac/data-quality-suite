"""Data Quality Suite - shared tool header.

Every bundled tool renders through this module so the in-tool experience is
consistent across the suite:

    - eyebrow: the suite name + the tool's lifecycle phase
    - tool identity: glyph, name, description (NO version: the suite never
      displays tool versions)
    - secondary navigation: the tool's views as tabs, clearly subordinated to
      the suite sidebar

The suite sidebar (rendered by ``app.py`` on every run) stays visible while a
tool is open, so leaving a tool is always one click.
"""
from __future__ import annotations

from html import escape

import streamlit as st

from i18n.catalog import t
from tools.registry import get_tool, tool_glyph


def _e(value) -> str:
    return escape(str(value))


def render_tool_header(
    tool_id: str,
    views: list[tuple[str, str]],
    state_key: str = "nav_view",
) -> str:
    """Render the suite-consistent tool header and view tabs.

    ``views`` is an ordered list of ``(view_key, translated_label)`` pairs.
    The selected view key is persisted in ``st.session_state[state_key]``
    and returned.
    """
    tool = get_tool(tool_id)
    lang = st.session_state.get("lang", "en")
    keys = [key for key, _ in views]
    current = st.session_state.get(state_key, keys[0])
    if current not in keys:
        current = keys[0]

    if tool is not None:
        st.markdown(
            f'<div class="tool-head">'
            f'<div class="tool-head-eyebrow">{_e(t("phase_" + str(tool["phase"]), lang))}</div>'
            f'<div class="tool-head-main">'
            f'<span class="tool-head-icon">{tool_glyph(tool)}</span>'
            f'<div class="tool-head-body">'
            f'<div class="tool-head-title">{_e(t(tool["name_key"], lang))}</div>'
            f'<div class="tool-head-desc">{_e(t(tool["desc_key"], lang))}</div>'
            f'</div></div></div>',
            unsafe_allow_html=True,
        )

    with st.container(key=f"toolnav-{tool_id}"):
        view = st.segmented_control(
            t("tool_views_label", lang),
            options=keys,
            default=current,
            format_func=lambda key: dict(views)[key],
            key=f"toolnav_{tool_id}",
            required=True,
            label_visibility="collapsed",
            width="stretch",
        )
    st.session_state[state_key] = view
    return view
