from __future__ import annotations

import json
from pathlib import Path

import pytest

from onboard_doctor.core import inspect_repository
from onboard_doctor.cli import main
from onboard_doctor.models import Status
from onboard_doctor.reporters import render_json


def _write(path: Path, content: str = "content\n") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _make_good_repo(path: Path) -> None:
    _write(path / "README.md", "# Example\n\n[Contributing](CONTRIBUTING.md)\n")
    _write(path / "LICENSE", "MIT\n")
    _write(path / "CONTRIBUTING.md", "# Contributing\n")
    _write(path / "CODE_OF_CONDUCT.md", "# Code of Conduct\n")
    _write(
        path / "pyproject.toml",
        "[project]\nname='example'\nversion='0.1.0'\nrequires-python='>=3.11'\n",
    )
    _write(path / "tests" / "test_example.py", "def test_example():\n    assert True\n")
    _write(path / ".github" / "workflows" / "test.yml", "name: test\n")


def test_good_repository_passes_core_checks(tmp_path: Path) -> None:
    _make_good_repo(tmp_path)

    report = inspect_repository(tmp_path)

    assert not report.has_errors
    assert all(finding.status is not Status.ERROR for finding in report.findings)


def test_broken_relative_link_is_reported(tmp_path: Path) -> None:
    _write(tmp_path / "README.md", "# Example\n\n[Missing](docs/nope.md)\n")
    _write(tmp_path / "pyproject.toml", "[project]\nname='example'\nversion='0.1.0'\nrequires-python='>=3.11'\n")

    report = inspect_repository(tmp_path, selected=["links"])

    links = next(finding for finding in report.findings if finding.check_id == "links")
    assert links.status is Status.ERROR
    assert "docs/nope.md" in (links.evidence or "")


def test_link_outside_repository_is_reported(tmp_path: Path) -> None:
    _write(tmp_path / "README.md", "# Example\n\n[Outside](../outside.md)\n")
    _write(tmp_path / "pyproject.toml", "[project]\nname='example'\nversion='0.1.0'\nrequires-python='>=3.11'\n")
    _write(tmp_path.parent / "outside.md")

    report = inspect_repository(tmp_path, selected=["links"])

    links = next(finding for finding in report.findings if finding.check_id == "links")
    assert links.status is Status.ERROR
    assert "outside repository" in (links.evidence or "")


def test_dynamic_version_passes_strict_metadata_check(tmp_path: Path, capsys) -> None:
    _write(
        tmp_path / "pyproject.toml",
        '[project]\nname = "example"\nrequires-python = ">=3.11"\ndynamic = ["version"]\n',
    )

    code = main([str(tmp_path), "--checks", "metadata", "--strict", "--format", "json"])

    assert code == 0
    metadata = json.loads(capsys.readouterr().out)["findings"][-1]
    assert metadata["check_id"] == "metadata"
    assert metadata["status"] == "pass"


@pytest.mark.parametrize(
    ("fields", "missing"),
    [
        ('dynamic = ["name", "version", "requires-python"]', "name"),
        ('name = "example"\ndynamic = ["version"]', "requires-python"),
        ('name = "example"\ndynamic = ["requires-python", "readme"]', "version"),
        ('name = "example"\ndynamic = "version"', "version, requires-python"),
        ('name = "example"\ndynamic = ["version", 1]', "version, requires-python"),
    ],
)
def test_metadata_reports_only_missing_fields(tmp_path: Path, fields: str, missing: str) -> None:
    _write(tmp_path / "pyproject.toml", f"[project]\n{fields}\n")

    report = inspect_repository(tmp_path, selected=["metadata"])

    metadata = next(finding for finding in report.findings if finding.check_id == "metadata")
    assert metadata.status is Status.WARN
    assert metadata.evidence == missing


def test_non_table_project_does_not_declare_fields(tmp_path: Path) -> None:
    _write(tmp_path / "pyproject.toml", "project = 42\n")

    report = inspect_repository(tmp_path, selected=["metadata"])

    metadata = next(finding for finding in report.findings if finding.check_id == "metadata")
    assert metadata.status is Status.WARN
    assert metadata.evidence == "name, version, requires-python"


def test_pyproject_alone_does_not_count_as_test_configuration(tmp_path: Path) -> None:
    _write(tmp_path / "README.md", "# Example\n")
    _write(tmp_path / "pyproject.toml", "[project]\nname='example'\nversion='0.1.0'\nrequires-python='>=3.11'\n")

    report = inspect_repository(tmp_path, selected=["tests"])

    tests = next(finding for finding in report.findings if finding.check_id == "tests")
    assert tests.status is Status.WARN


def test_missing_readme_is_an_error_even_with_other_missing_documents(tmp_path: Path) -> None:
    report = inspect_repository(tmp_path, selected=["docs"])

    docs = next(finding for finding in report.findings if finding.check_id == "docs")
    assert docs.status is Status.ERROR


def test_invalid_path_has_exit_code_two(tmp_path: Path, capsys) -> None:
    code = main([str(tmp_path / "missing")])

    assert code == 2
    assert "does not exist" in capsys.readouterr().out


def test_json_report_has_stable_top_level_fields(tmp_path: Path) -> None:
    _make_good_repo(tmp_path)

    payload = json.loads(render_json(inspect_repository(tmp_path)))

    assert set(payload) == {"repository", "summary", "findings"}
    assert {"check_id", "title", "status", "message", "evidence", "suggestion"} <= set(payload["findings"][0])
