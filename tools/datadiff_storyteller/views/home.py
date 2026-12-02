from __future__ import annotations
import streamlit as st
from tools.datadiff_storyteller.ui.components import card, kpi_grid, ok_box, section, warn_box
from tools.datadiff_storyteller.i18n.catalog import t
from tools.datadiff_storyteller.i18n.helpers import get_lang
from tools.datadiff_storyteller.core.scoring import sort_findings


def render() -> None:
    _lang = get_lang()
    how_col, status_col = st.columns(2, gap="large")
    with how_col:
        section(t("sec_how", lang=_lang))
        steps = "".join(f"<li>{t(k, lang=_lang)}</li>" for k in ("guide_1", "guide_2", "guide_3"))
        card(f"<ol>{steps}</ol>")

    with status_col:
        section(t("sec_session", lang=_lang))
        if "analysis" not in st.session_state:
            kpi_grid([
                {"label": "BASELINE ROWS", "value": "-", "tone": "neutral"},
                {"label": "COMPARE ROWS", "value": "-", "tone": "neutral"},
                {"label": "COMMON COLS", "value": "-", "tone": "neutral"},
                {"label": "FINDINGS", "value": "-", "tone": "neutral"},
            ])
            warn_box(t("home_no_analysis_msg", lang=_lang))
        else:
            a = st.session_state["analysis"]
            findings = sort_findings(a["findings"])
            common = len([m for m in a["mappings"] if m.baseline_column and m.compare_column])
            rb = a.get("meta_baseline", {}).get("rows", "-")
            rc = a.get("meta_compare", {}).get("rows", "-")
            kpi_grid([
                {"label": "BASELINE ROWS", "value": f"{rb:,}".replace(",", " ") if isinstance(rb, int) else str(rb), "tone": "neutral"},
                {"label": "COMPARE ROWS", "value": f"{rc:,}".replace(",", " ") if isinstance(rc, int) else str(rc), "tone": "neutral"},
                {"label": "COMMON COLS", "value": str(common), "tone": "neutral"},
                {"label": "FINDINGS", "value": str(len(findings)), "tone": "neutral"},
            ])
            critical = sum(1 for f in findings if f.severity == "critical")
            ok_box(t("home_has_analysis_2", lang=_lang, total=len(findings), critical=critical))
