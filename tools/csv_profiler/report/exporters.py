"""CSV Profiler - report exporters (JSON / Markdown / HTML)."""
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
    lines.append("# CSV Profiler Report")
    lines.append("")
    lines.append("## Dataset")
    lines.append("")
    lines.append(f"- file: {_md(p.get('filename', '-'))}")
    lines.append(f"- rows: {p.get('rows', 0)}")
    lines.append(f"- columns: {p.get('cols', 0)}")
    lines.append(f"- duplicate rows: {p.get('duplicate_row_count', 0)} ({p.get('duplicate_rate', 0):.2%})")
    lines.append(f"- null cells: {p.get('null_cells', 0)} / {p.get('total_cells', 0)}")
    lines.append(f"- memory: {p.get('memory_mb', 0)} MB")
    lines.append(f"- **quality score: {p.get('quality_score', 0)}/100**")
    lines.append("")
    lines.append("## Columns")
    lines.append("")
    lines.append("| column | type | nulls | unique | quality | issues | pattern |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    for c in p.get("columns", []):
        issues = ", ".join(c.get("issues", [])) or "-"
        pattern = c.get("pattern_name") or "-"
        lines.append(
            f"| {_md(c['name'])} | {c['dtype_inferred']} | {c['null_count']} "
            f"({c['null_rate']:.1%}) | {c['unique_count']} | {c['quality_score']}/100 "
            f"| {_md(issues)} | {_md(pattern)} |"
        )
    lines.append("")
    if p.get("correlations"):
        lines.append("## Correlations")
        lines.append("")
        for pair in p["correlations"]:
            direction = f" ({pair['direction']})" if pair.get("direction") else ""
            lines.append(
                f"- {pair['left']} x {pair['right']}: {pair['method']} = "
                f"{pair['strength']}{direction}"
            )
        lines.append("")
    if p.get("recommendations"):
        lines.append("## Recommendations")
        lines.append("")
        for r in p["recommendations"]:
            tool = f" -> {r['tool']}" if r.get("tool") else ""
            lines.append(f"- [{r['severity']}] {r['code']}{tool}")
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
    "table{width:100%;border-collapse:collapse;font-size:13px}"
    "th,td{text-align:left;padding:6px 8px;border-bottom:1px solid #eef0f4;"
    "vertical-align:top}"
    "th{color:#6b7280;font-weight:600;text-transform:uppercase;font-size:11px;letter-spacing:.04em}"
    "code{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12px;"
    "background:#f3f4f6;padding:1px 5px;border-radius:4px}"
    ".badge{display:inline-block;padding:1px 8px;border-radius:999px;font-size:11px;font-weight:600}"
    ".high{background:#fee2e2;color:#991b1b}.medium{background:#fef3c7;color:#92400e}"
    ".low{background:#cffafe;color:#155e75}.info{background:#dcfce7;color:#166534}"
)


def _esc(value) -> str:
    return html.escape(_txt(value))


def export_html(payload: dict[str, Any]) -> str:
    p = payload
    out: list[str] = []
    out.append('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">')
    out.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    out.append(f"<title>CSV Profiler Report</title><style>{_CSS}</style></head><body>")
    out.append("<header><h1>CSV Profiler Report</h1></header><main>")

    out.append("<section><h2>Dataset</h2>")
    out.append(
        f"<p>file <code>{_esc(p.get('filename'))}</code> - "
        f"{p.get('rows', 0)} rows x {p.get('cols', 0)} columns - "
        f"{p.get('duplicate_row_count', 0)} duplicate rows - "
        f"{p.get('null_cells', 0)}/{p.get('total_cells', 0)} null cells - "
        f"<b>quality {p.get('quality_score', 0)}/100</b></p></section>"
    )

    out.append("<section><h2>Columns</h2><table><thead><tr>"
               "<th>column</th><th>type</th><th>nulls</th><th>unique</th>"
               "<th>quality</th><th>issues</th></tr></thead><tbody>")
    for c in p.get("columns", []):
        issues = ", ".join(c.get("issues", [])) or "-"
        out.append(
            f"<tr><td><code>{_esc(c['name'])}</code></td><td>{_esc(c['dtype_inferred'])}</td>"
            f"<td>{c['null_count']} ({c['null_rate']:.1%})</td><td>{c['unique_count']}</td>"
            f"<td>{c['quality_score']}/100</td><td>{_esc(issues)}</td></tr>"
        )
    out.append("</tbody></table></section>")

    if p.get("correlations"):
        out.append("<section><h2>Correlations</h2><table><thead><tr>"
                   "<th>left</th><th>right</th><th>method</th><th>strength</th></tr>"
                   "</thead><tbody>")
        for pair in p["correlations"]:
            out.append(
                f"<tr><td><code>{_esc(pair['left'])}</code></td>"
                f"<td><code>{_esc(pair['right'])}</code></td>"
                f"<td>{_esc(pair['method'])}</td><td>{pair['strength']}</td></tr>"
            )
        out.append("</tbody></table></section>")

    if p.get("recommendations"):
        out.append("<section><h2>Recommendations</h2><table><thead><tr>"
                   "<th>severity</th><th>finding</th><th>tool</th></tr></thead><tbody>")
        for r in p["recommendations"]:
            tool = r.get("tool") or "-"
            out.append(
                f"<tr><td><span class=\"badge {_esc(r['severity'])}\">{_esc(r['severity'])}</span></td>"
                f"<td>{_esc(r['code'])}</td><td><code>{_esc(tool)}</code></td></tr>"
            )
        out.append("</tbody></table></section>")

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
