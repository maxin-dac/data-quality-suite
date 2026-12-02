"""Data Quality Suite - tool registry.

Single source of truth for the eight bundled tools: identity, phase in the
data quality lifecycle, logo glyph and lazy entry point.

Note: the suite UI never displays tool versions. The VERSION files remain
inside each tool package only for traceability of the bundled copies.
"""
from __future__ import annotations

import importlib
import pathlib
from typing import Any, Callable

ROOT = pathlib.Path(__file__).resolve().parent  # .../tools

_SVG = (
    '<svg class="logo-ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
)

HOME_GLYPH = (
    '<path d="M4 11.2l8-6.7 8 6.7"/><path d="M6 9.8V19h12V9.8"/>'
    '<path d="M10 19v-4.5h4V19"/>'
)

GLYPHS: dict[str, str] = {
    "csv_profiler": (
        '<path d="M4 19v-6"/><path d="M9 19V5"/><path d="M14 19v-8"/>'
        '<circle cx="17" cy="15.5" r="3.2"/><path d="M19.4 17.9l1.8 1.8"/>'
    ),
    "csv_cleaner": (
        '<path d="M14 6l4 4-7 7-4-4z"/><path d="M7 13l-1.5 5.5L11 17"/>'
    ),
    "data_contract_studio": (
        '<path d="M4 7h16"/><path d="M4 12h10"/><path d="M4 17h7"/>'
        '<path d="M17 14l2 2 3-4"/>'
    ),
    "synthetic_data_forge": (
        '<path d="M9 4.5h6"/><path d="M10 4.5v5L6 16.7a2.2 2.2 0 0 0 2 3.2h8'
        'a2.2 2.2 0 0 0 2-3.2L14 9.5v-5"/><path d="M7.7 13.5h8.6"/>'
    ),
    "merge_validator": (
        '<circle cx="17.5" cy="17" r="2.6"/><circle cx="6.5" cy="6" r="2.6"/>'
        '<path d="M6.5 8.6V12a4 4 0 0 0 4 4h4.3"/>'
    ),
    "datadiff_storyteller": (
        '<ellipse cx="9" cy="6" rx="5" ry="2"/>'
        '<path d="M4 6v12c0 1.1 2.24 2 5 2s5-.9 5-2V6"/>'
        '<path d="M4 12c0 1.1 2.24 2 5 2s5-.9 5-2"/>'
        '<path d="M16 9l4 3-4 3"/><path d="M20 12h-6"/>'
    ),
    "privacy_risk_lens": (
        '<path d="M12 2l8 3v6c0 5-3.4 8.8-8 11-4.6-2.2-8-6-8-11V5z"/>'
    ),
    "pii_redactor": (
        '<path d="M12 4.5l5.5 2.4v4.1c0 3.5-2.3 6-5.5 7-3.2-1-5.5-3.5-5.5-7V6.9z"/>'
        '<rect x="9.7" y="11" width="4.6" height="3.4" rx="0.9"/>'
        '<path d="M10.6 11V9.9a1.4 1.4 0 0 1 2.8 0V11"/>'
    ),
}

# tool_id -> (name_key, desc_key, phase index 1..4)
_IDS: dict[str, tuple[str, str, int]] = {
    "csv_profiler": ("tool_csv_profiler", "tool_csv_profiler_desc", 1),
    "csv_cleaner": ("tool_csv_cleaner", "tool_csv_cleaner_desc", 1),
    "data_contract_studio": ("tool_data_contract_studio", "tool_data_contract_studio_desc", 2),
    "synthetic_data_forge": ("tool_synthetic_data_forge", "tool_synthetic_data_forge_desc", 2),
    "merge_validator": ("tool_merge_validator", "tool_merge_validator_desc", 3),
    "datadiff_storyteller": ("tool_datadiff_storyteller", "tool_datadiff_storyteller_desc", 3),
    "privacy_risk_lens": ("tool_privacy_risk_lens", "tool_privacy_risk_lens_desc", 4),
    "pii_redactor": ("tool_pii_redactor", "tool_pii_redactor_desc", 4),
}

TOOLS: list[dict[str, Any]] = [
    {
        "id": tool_id,
        "pkg": tool_id,
        "name_key": name_key,
        "desc_key": desc_key,
        "phase": phase,
    }
    for tool_id, (name_key, desc_key, phase) in _IDS.items()
]

PHASES: list[dict[str, Any]] = [
    {
        "id": i,
        "label": f"phase_{i}",
        "tools": [tool for tool in TOOLS if tool["phase"] == i],
    }
    for i in range(1, 5)
]


def get_tool(tool_id: str) -> dict[str, Any] | None:
    for tool in TOOLS:
        if tool["id"] == tool_id:
            return tool
    return None


def tool_glyph(tool: dict[str, Any]) -> str:
    return _SVG.format(body=GLYPHS[tool["id"]])


def load_pages(pkg: str) -> Callable[[], None]:
    """Lazy import so a missing optional dependency only breaks one tool."""
    module = importlib.import_module(f"tools.{pkg}.pages")
    return module.render
