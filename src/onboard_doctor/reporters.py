from __future__ import annotations

import json

from .models import Finding, Report, Status


def render_json(report: Report) -> str:
    return json.dumps(report.as_dict(), ensure_ascii=False, indent=2) + "\n"


def render_text(report: Report) -> str:
    lines = [f"Repository: {report.repository}", ""]
    for finding in report.findings:
        lines.append(_format_finding(finding))
    lines.extend(["", _summary_line(report)])
    return "\n".join(lines) + "\n"


def render_markdown(report: Report) -> str:
    lines = ["# Onboard Doctor report", "", f"Repository: `{report.repository}`", ""]
    lines.append("| Status | Check | Message | Evidence |")
    lines.append("| --- | --- | --- | --- |")
    for finding in report.findings:
        evidence = (finding.evidence or "").replace("|", "\\|")
        message = finding.message.replace("|", "\\|")
        lines.append(f"| {finding.status.value} | {finding.title} | {message} | {evidence} |")
    lines.extend(["", f"**Summary** {_summary_line(report)}", ""])
    return "\n".join(lines)


def _format_finding(finding: Finding) -> str:
    status = finding.status.value.upper()
    line = f"[{status}] {finding.title} — {finding.message}"
    if finding.evidence:
        line += f" ({finding.evidence})"
    if finding.suggestion:
        line += f" Suggestion: {finding.suggestion}"
    return line


def _summary_line(report: Report) -> str:
    counts = report.counts
    return (
        f"{counts[Status.PASS.value]} passed, "
        f"{counts[Status.WARN.value]} warnings, "
        f"{counts[Status.ERROR.value]} errors, "
        f"{counts[Status.SKIP.value]} skipped"
    )
