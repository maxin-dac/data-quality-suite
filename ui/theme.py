"""Data Quality Suite - theme pipeline.

Stylesheet order (later rules win):

    1. assets/styles.css  - shared component library (cards, KPI grids,
       findings, badges, Streamlit widget polish)
    2. assets/suite.css   - suite chrome: sidebar, navigation, tool header,
       tabs
    3. assets/hub.css     - hub (home page) layout
    4. generated icon CSS - one background-image glyph per nav button, built
       from the registry so the sidebar icons can never drift from the tool
       identity

Per-tool styles.css files are deliberately NOT loaded inside the suite: the
suite owns the chrome (sidebar + headers), tools own their content only.
"""
from __future__ import annotations

import pathlib
from urllib.parse import quote

import streamlit as st


ROOT = pathlib.Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"


def _read(path: pathlib.Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return ""


def _icon_uri(body: str, color: str) -> str:
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' "
        f"stroke='{color}' stroke-width='1.8' stroke-linecap='round' "
        f"stroke-linejoin='round'>{body}</svg>"
    )
    return "data:image/svg+xml," + quote(svg, safe="")


def _nav_icon_css() -> str:
    """Icon per sidebar nav button.

    Buttons are keyed ``snav-<tool_id>``; Streamlit exposes the element
    container as ``.st-key-snav-<tool_id>`` (underscores may be normalised to
    dashes depending on the Streamlit version, so both spellings are
    emitted). The active button is the ``primary`` one (white glyph).
    """
    from tools.registry import GLYPHS, HOME_GLYPH

    rules: list[str] = []
    glyphs = {**GLYPHS, "home": HOME_GLYPH}
    for tool_id, body in glyphs.items():
        for slug in (f"snav-{tool_id}", f"snav-{tool_id}".replace("_", "-")):
            sel = f".st-key-{slug}"
            base = (
                f"{sel} button{{padding-left:38px!important;text-align:left!important;"
                f'background-image:url("{_icon_uri(body, "#475569")}")!important;'
                f"background-repeat:no-repeat!important;background-position:12px 50%!important;"
                f"background-size:17px 17px!important}}"
            )
            active = (
                f'{sel} button[kind="primary"]{{'
                f'background-image:url("{_icon_uri(body, "#ffffff")}")!important}}'
            )
            rules.append(base)
            rules.append(active)
    return "\n".join(rules)


def read_css() -> str:
    css = _read(ASSETS / "styles.css")
    css += "\n" + _read(ASSETS / "suite.css")
    css += "\n" + _read(ASSETS / "hub.css")
    css += "\n" + _nav_icon_css()
    return css


def load_css() -> None:
    st.markdown(f"<style>{read_css()}</style>", unsafe_allow_html=True)
