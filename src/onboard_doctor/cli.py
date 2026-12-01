from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .core import CHECK_ORDER, inspect_repository
from .models import Status
from .reporters import render_json, render_markdown, render_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="onboard-doctor",
        description="Read-only onboarding diagnostics for a Python repository.",
    )
    parser.add_argument("path", nargs="?", type=Path, default=Path.cwd())
    parser.add_argument("--format", choices=("text", "markdown", "json"), default="text")
    parser.add_argument("--output", type=Path, help="Write the report to a file instead of stdout.")
    parser.add_argument("--checks", help="Comma-separated check ids to run.")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failures.")
    parser.add_argument("--quiet", action="store_true", help="Print only the final status line.")
    parser.add_argument("--version", action="version", version=__version__)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    selected = _parse_checks(args.checks, parser)
    report = inspect_repository(args.path.resolve(), selected)

    if args.quiet:
        output = _quiet_summary(report, args.strict)
    elif args.format == "json":
        output = render_json(report)
    elif args.format == "markdown":
        output = render_markdown(report)
    else:
        output = render_text(report)

    try:
        if args.output:
            args.output.write_text(output, encoding="utf-8")
        else:
            sys.stdout.write(output)
    except OSError as exc:
        parser.error(f"could not write report: {exc}")
    return _exit_code(report, args.strict)


def _parse_checks(value: str | None, parser: argparse.ArgumentParser) -> list[str] | None:
    if value is None:
        return None
    checks = [item.strip() for item in value.split(",") if item.strip()]
    unknown = sorted(set(checks) - set(CHECK_ORDER))
    if unknown:
        parser.error(f"unknown check id(s): {', '.join(unknown)}")
    return checks


def _exit_code(report, strict: bool) -> int:
    if report.findings and report.findings[0].check_id == "repository" and report.findings[0].status is Status.ERROR:
        return 2
    if report.has_errors or (strict and report.counts[Status.WARN.value] > 0):
        return 1
    return 0


def _quiet_summary(report, strict: bool) -> str:
    code = _exit_code(report, strict)
    state = "failed" if code else "passed"
    counts = report.counts
    return f"{state}: {counts['error']} errors, {counts['warn']} warnings, {counts['pass']} passed\n"
