"""Merge Validator - report exporters (JSON / Markdown / HTML)."""
from __future__ import annotations

import html
import json
from typing import Any


def _txt(value):
    return "" if value is None else str(value)


def _md(value):
    s = _txt(value)
    s = s.replace("\\", "\\\\")
    s = s.replace("\r\n", "<br>").replace("\r", "<br>").replace("\n", "<br>")
    s = s.replace("|", "\\|")
    return s


def export_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=True, default=str)


def export_markdown(payload: dict[str, Any]) -> str:
    p = payload
    lines: list[str] = []
    lines.append("# Merge Validation Report")
    lines.append("")
    lines.append("## Inputs")
    lines.append("")
    lines.append(f"- left: {_md(p.get('left_name', '-'))} ({p.get('left_rows', 0)} rows, {p.get('left_cols', 0)} cols)")
    lines.append(f"- right: {_md(p.get('right_name', '-'))} ({p.get('right_rows', 0)} rows, {p.get('right_cols', 0)} cols)")
    lines.append(f"- join keys: {_md(p.get('left_key', '-'))} = {_md(p.get('right_key', '-'))}")
    lines.append("")

    k = p.get("keys") or {}
    lines.append("## Key analysis")
    lines.append("")
    lines.append(f"- relation: {k.get('relation', '-')}")
    lines.append(f"- unique values: {k.get('left_unique', 0)} left / {k.get('right_unique', 0)} right")
    lines.append(f"- match rate: {k.get('match_rate_left', 0):.1%} left / {k.get('match_rate_right', 0):.1%} right")
    lines.append(f"- orphan rows: {k.get('orphan_left_rows', 0)} left / {k.get('orphan_right_rows', 0)} right")
    lines.append("")

    c = p.get("compat") or {}
    lines.append("## Key compatibility")
    lines.append("")
    lines.append(f"- types: {c.get('left_type', '-')} x {c.get('right_type', '-')} -> {c.get('level', '-')}")
    if c.get("message"):
        lines.append(f"- {_md(c['message'])}")
    if c.get("case_variants"):
        lines.append(f"- case variants: {c['case_variants']} values match only after lowercasing")
    if c.get("space_variants"):
        lines.append(f"- whitespace variants: {c['space_variants']} values match only after trimming")
    lines.append("")

    j = p.get("join") or {}
    if j:
        lines.append(f"## Join simulation ({j.get('how', '-')})")
        lines.append("")
        lines.append(f"- output rows: {j.get('rows_out', 0)} (inflation x{j.get('inflation', 1)})")
        lines.append(f"- left rows matched several times: {j.get('duplicated_left_rows', 0)}")
        if j.get("null_leaks"):
            lines.append("- NULL leaks: " + ", ".join(
                f"`{_md(col)}` +{leak:.1%}" for col, leak in j["null_leaks"].items()))
        if j.get("collided_columns"):
            lines.append(f"- column collisions: {', '.join(_md(c2) for c2 in j['collided_columns'])}")
        lines.append("")
    return "\n".join(lines)


_CSS = (
    "*{box-sizing:border-box;margin:0;padding:0}"
    "body{font-family:-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;"
    "background:#f5f7fb;color:#1f2937;line-height:1.5}"
    "header{background:#2f6bed;color:#fff;padding:18px 28px}"
    "header h1{font-size:20px;font-weight:700}"
    "main{max-width:1100px;margin:0 auto;padding:24px 28px}"
    "section{background:#fff;border:1px solid #e5e7eb;border-radius:10px;"
    "padding:18px 20px;margin-bottom:18px}"
    "h2{font-size:15px;font-weight:700;margin-bottom:12px;color:#111827}"
    "code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12px;"
    "background:#f3f4f6;padding:1px 5px;border-radius:4px}"
)


def _esc(value) -> str:
    return html.escape(_txt(value))


def export_html(payload: dict[str, Any]) -> str:
    p = payload
    out: list[str] = []
    out.append('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">')
    out.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    out.append(f"<title>Merge Validation Report</title><style>{_CSS}</style></head><body>")
    out.append("<header><h1>Merge Validation Report</h1></header><main>")

    out.append("<section><h2>Inputs</h2>")
    out.append(
        f"<p>left <code>{_esc(p.get('left_name'))}</code> ({p.get('left_rows', 0)} rows) - "
        f"right <code>{_esc(p.get('right_name'))}</code> ({p.get('right_rows', 0)} rows) - "
        f"keys <code>{_esc(p.get('left_key'))} = {_esc(p.get('right_key'))}</code></p></section>"
    )

    k = p.get("keys") or {}
    out.append("<section><h2>Key analysis</h2>")
    out.append(
        f"<p>relation <b>{_esc(k.get('relation', '-'))}</b> - "
        f"unique {k.get('left_unique', 0)} / {k.get('right_unique', 0)} - "
        f"match rate {k.get('match_rate_left', 0):.1%} / {k.get('match_rate_right', 0):.1%} - "
        f"orphans {k.get('orphan_left_rows', 0)} / {k.get('orphan_right_rows', 0)}</p></section>"
    )

    c = p.get("compat") or {}
    out.append("<section><h2>Key compatibility</h2>")
    out.append(
        f"<p>types <code>{_esc(c.get('left_type'))}</code> x <code>{_esc(c.get('right_type'))}</code> "
        f"-> <b>{_esc(c.get('level'))}</b>"
        + (f" - {_esc(c.get('message'))}" if c.get("message") else "")
        + "</p></section>"
    )

    j = p.get("join") or {}
    if j:
        out.append(f"<section><h2>Join simulation ({_esc(j.get('how'))})</h2>")
        out.append(
            f"<p>{j.get('rows_out', 0)} output rows (inflation x{j.get('inflation', 1)}) - "
            f"{j.get('duplicated_left_rows', 0)} left rows matched several times</p>"
        )
        if j.get("null_leaks"):
            leaks = ", ".join(
                f"<code>{_esc(col)}</code> +{leak:.1%}"
                for col, leak in j["null_leaks"].items()
            )
            out.append(f"<p>NULL leaks: {leaks}</p>")
        out.append("</section>")

    out.append("</main></body></html>")
    return "".join(out)


def export_report(payload: dict[str, Any], fmt: str) -> str:
    f = _txt(fmt).lower()
    if f == "json":
        return export_json(payload)
    if f in ("md", "markdown"):
        return export_markdown(payload)
    if f == "html":
        return export_html(payload)
    raise ValueError(f"unknown export format: {fmt}")
