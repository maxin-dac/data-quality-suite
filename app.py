"""Data Quality Suite - one app, eight tools, one shared workspace.

Navigation model (v1.1):
  - a persistent suite sidebar rendered on EVERY page: brand, home, the eight
    tools grouped by lifecycle phase, shared workspace, language switch
  - the hub (home page) presents the lifecycle and the tool catalog
  - opening a tool keeps the suite sidebar visible, so going back to the hub
    (or to any other tool) is always one click - no page reload ever needed
  - tool versions are intentionally never displayed inside the suite

Session isolation: the suite owns ``lang``, ``suite_tool``, ``workspace`` and
every ``suite_`` / ``ws_`` / ``snav`` prefixed key. All other session keys
belong to the active tool only and are wiped when switching tools, so no state
bleeds between tools. Data hands off between tools through the shared
workspace.
"""
from __future__ import annotations

import importlib
from html import escape
from urllib.parse import quote

import streamlit as st

from i18n.catalog import t
from tools.registry import PHASES, TOOLS, get_tool, tool_glyph
from ui import workspace as ws
from ui.theme import load_css


_FAV_BODY = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'>"
    "<rect width='24' height='24' rx='6' fill='#4f46e5'/>"
    "<g fill='none' stroke='#ffffff' stroke-width='1.8' "
    "stroke-linecap='round' stroke-linejoin='round'>"
    "<rect x='4' y='4' width='7' height='7' rx='1.6'/>"
    "<rect x='13' y='4' width='7' height='7' rx='1.6'/>"
    "<rect x='4' y='13' width='7' height='7' rx='1.6'/>"
    "<path d='M13.5 16.7l2.1 2.1 4.2-4.6'/>"
    "</g></svg>"
)
FAVICON = "data:image/svg+xml," + quote(_FAV_BODY, safe="")

_SUITE_LOGO = (
    '<svg class="logo-ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
    '<rect x="4" y="4" width="7" height="7" rx="1.6"/>'
    '<rect x="13" y="4" width="7" height="7" rx="1.6"/>'
    '<rect x="4" y="13" width="7" height="7" rx="1.6"/>'
    '<path d="M13.5 16.7l2.1 2.1 4.2-4.6"/>'
    '</svg>'
)

_GLOBAL_KEYS = {"lang", "suite_tool", "_active_tool", "workspace", "suite_lang"}
_RESERVED_PREFIXES = ("suite_", "ws_", "snav")


def _e(value) -> str:
    return escape(str(value))


def init_state() -> None:
    st.session_state.setdefault("lang", "fr")
    st.session_state.setdefault("suite_tool", "home")
    if not isinstance(st.session_state.get("workspace"), dict):
        st.session_state["workspace"] = {}


def _switch(tool_id: str) -> None:
    """on_click callback shared by every nav button and hub card."""
    st.session_state.suite_tool = tool_id


def _isolate_tool_state() -> None:
    """One tool at a time: entering a tool wipes the previous tool's session
    keys (widget state, loaded data, options) so nothing bleeds across tools.
    Suite-owned keys and the shared workspace survive."""
    current = st.session_state.get("suite_tool", "home")
    if st.session_state.get("_active_tool", "home") == current:
        return
    for key in list(st.session_state.keys()):
        if key in _GLOBAL_KEYS or key.startswith(_RESERVED_PREFIXES):
            continue
        del st.session_state[key]
    st.session_state["_active_tool"] = current


# ---------------------------------------------------------------------------
# sidebar - persistent on every page
# ---------------------------------------------------------------------------
def _nav_button(tool_id: str, label: str, active: bool) -> None:
    st.button(
        label,
        key=f"snav-{tool_id}",
        on_click=_switch,
        args=(tool_id,),
        use_container_width=True,
        type="primary" if active else "secondary",
    )


def _render_sidebar() -> None:
    lang = st.session_state.get("lang", "fr")
    current = st.session_state.get("suite_tool", "home")
    with st.sidebar:
        st.markdown(
            f'<div class="suite-side-brand">'
            f'<span class="suite-side-logo">{_SUITE_LOGO}</span>'
            f'<span class="suite-side-copy">'
            f"<strong>{_e(t('app_name', lang))}</strong>"
            f"<small>{_e(t('side_tagline', lang))}</small>"
            f"</span></div>",
            unsafe_allow_html=True,
        )
        _nav_button("home", t("nav_home", lang), current == "home")
        for phase in PHASES:
            st.markdown(
                f'<div class="suite-side-phase">{_e(t(phase["label"], lang))}</div>',
                unsafe_allow_html=True,
            )
            for tool in phase["tools"]:
                _nav_button(
                    tool["id"],
                    t(tool["name_key"], lang),
                    current == tool["id"],
                )
        st.divider()
        ws.render_sidebar_panel()
        st.divider()
        choice = st.segmented_control(
            t("language_label", lang),
            ["FR", "EN"],
            default="FR" if lang == "fr" else "EN",
            key="suite_lang",
            required=True,
            label_visibility="collapsed",
        )
        new_lang = "fr" if choice == "FR" else "en"
        if choice is not None and new_lang != lang:
            st.session_state.lang = new_lang
            st.rerun()
        st.caption(t("side_footer", lang))


# ---------------------------------------------------------------------------
# hub (home page)
# ---------------------------------------------------------------------------
def _tool_card(tool: dict, lang: str) -> None:
    phase_label = t(f"phase_{tool['phase']}_short", lang)
    st.markdown(
        f'<div class="hub-card">'
        f'<div class="hub-card-top">'
        f'<span class="hub-card-icon">{tool_glyph(tool)}</span>'
        f'<span class="hub-card-phase">{_e(phase_label)}</span>'
        f"</div>"
        f'<div class="hub-card-name">{_e(t(tool["name_key"], lang))}</div>'
        f'<div class="hub-card-desc">{_e(t(tool["desc_key"], lang))}</div>'
        f"</div>",
        unsafe_allow_html=True,
    )
    st.button(
        t("hub_open", lang),
        key=f"snav-open-{tool['id']}",
        on_click=_switch,
        args=(tool["id"],),
        use_container_width=True,
    )


def _render_hub() -> None:
    lang = st.session_state.get("lang", "fr")

    st.markdown(
        f'<div class="hub-hero">'
        f'<span class="hub-hero-logo">{_SUITE_LOGO}</span>'
        f'<span class="hub-hero-copy">'
        f"<strong>{_e(t('app_name', lang))}</strong>"
        f"<small>{_e(t('app_tagline', lang))}</small>"
        f"</span>"
        f'<span class="hub-hero-stats">{_e(t("hub_stats", lang))}</span>'
        f"</div>",
        unsafe_allow_html=True,
    )

    flow = "".join(
        f'<span class="hub-flow-step"><span class="hub-flow-num">{i}</span>'
        f"{_e(t(phase['label'], lang).split('· ', 1)[-1].strip())}</span>"
        + ("<span class='hub-flow-arrow'>→</span>" if i < len(PHASES) else "")
        for i, phase in enumerate(PHASES, start=1)
    )
    st.markdown(f'<div class="hub-flow">{flow}</div>', unsafe_allow_html=True)

    st.markdown(
        f'<div class="sec-h">{_e(t("hub_tools", lang))}</div>',
        unsafe_allow_html=True,
    )
    cards = [tool for phase in PHASES for tool in phase["tools"]]
    for row_start in range(0, len(cards), 4):
        cols = st.columns(4)
        for col, tool in zip(cols, cards[row_start:row_start + 4]):
            with col:
                _tool_card(tool, lang)

    ws.render_hub_panel()


# ---------------------------------------------------------------------------
# routing
# ---------------------------------------------------------------------------
def _render_tool(tool: dict) -> None:
    lang = st.session_state.get("lang", "fr")
    try:
        render = importlib.import_module(f"tools.{tool['pkg']}.pages").render
    except Exception as exc:  # missing optional dependency or broken install
        st.error(t("err_tool_load", lang, err=exc))
        return
    render()


def main() -> None:
    init_state()
    st.set_page_config(
        page_title=t("app_name", st.session_state.get("lang", "fr")),
        page_icon=FAVICON,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _isolate_tool_state()
    load_css()
    _render_sidebar()
    current = st.session_state.get("suite_tool", "home")
    if current == "home":
        _render_hub()
        return
    tool = get_tool(current)
    if tool is None:
        st.error(t("err_unknown_tool", st.session_state.get("lang", "fr")))
        return
    _render_tool(tool)


main()
