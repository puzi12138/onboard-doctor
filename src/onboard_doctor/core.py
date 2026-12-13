from __future__ import annotations

import re
import tomllib
from pathlib import Path
from typing import Callable, Iterable

from .models import Finding, Report, Status

CHECK_ORDER = (
    "repository",
    "docs",
    "metadata",
    "tests",
    "ci",
    "links",
    "sensitive-files",
)

_MARKDOWN_LINK = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
_EXCLUDED_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", ".mypy_cache"}
_SENSITIVE_NAMES = {".env", ".env.local", "id_rsa", "id_ed25519"}
_SENSITIVE_SUFFIXES = (".pem", ".key", ".p12", ".pfx")


def inspect_repository(path: Path, selected: Iterable[str] | None = None) -> Report:
    selected_ids = set(selected) if selected is not None else set(CHECK_ORDER)
    findings: list[Finding] = []

    repository_finding = check_repository(path)
    findings.append(repository_finding)
    if repository_finding.status is Status.ERROR:
        return Report(str(path), tuple(findings))

    checks: dict[str, Callable[[Path], Finding]] = {
        "docs": check_docs,
        "metadata": check_metadata,
        "tests": check_tests,
        "ci": check_ci,
        "links": check_links,
        "sensitive-files": check_sensitive_files,
    }
    for check_id in CHECK_ORDER[1:]:
        if check_id in selected_ids:
            findings.append(checks[check_id](path))
    return Report(str(path), tuple(findings))


def check_repository(path: Path) -> Finding:
    if not path.exists():
        return Finding(
            "repository",
            "Repository path",
            Status.ERROR,
            "The path does not exist.",
            suggestion="Pass an existing repository directory.",
        )
    if not path.is_dir():
        return Finding(
            "repository",
            "Repository path",
            Status.ERROR,
            "The path is not a directory.",
            evidence=str(path),
            suggestion="Pass the root directory of the repository.",
        )
    return Finding(
        "repository",
        "Repository path",
        Status.PASS,
        "The repository directory is readable.",
        evidence=str(path),
    )


def check_docs(path: Path) -> Finding:
    readme = _first_existing(path, "README.md", "README.rst", "README.txt")
    missing: list[str] = []
    if readme is None:
        return Finding(
            "docs",
            "Getting-started documents",
            Status.ERROR,
            "A README is required for first-time contributors.",
            suggestion="Add installation, usage, and development instructions.",
        )
    if not readme.read_text(encoding="utf-8", errors="replace").strip():
        return Finding(
            "docs",
            "Getting-started documents",
            Status.ERROR,
            "The README exists but is empty.",
            evidence=readme.name,
            suggestion="Add installation, usage, and development instructions.",
        )

    if not any((path / name).exists() for name in ("LICENSE", "LICENSE.md", "LICENCE")):
        missing.append("LICENSE")
    if not (path / "CONTRIBUTING.md").exists():
        missing.append("CONTRIBUTING.md")
    if not (path / "CODE_OF_CONDUCT.md").exists():
        missing.append("CODE_OF_CONDUCT.md")

    if missing:
        return Finding(
            "docs",
            "Getting-started documents",
            Status.WARN,
            "Some contributor-facing documents are missing.",
            evidence=", ".join(missing),
            suggestion="Add a license and explain how contributors can work with the project.",
        )
    return Finding(
        "docs",
        "Getting-started documents",
        Status.PASS,
        "README, license, contribution, and conduct documents are present.",
    )


def check_metadata(path: Path) -> Finding:
    pyproject = path / "pyproject.toml"
    setup_cfg = path / "setup.cfg"
    setup_py = path / "setup.py"
    if not any(file.exists() for file in (pyproject, setup_cfg, setup_py)):
        return Finding(
            "metadata",
            "Python project metadata",
            Status.ERROR,
            "No pyproject.toml, setup.cfg, or setup.py was found.",
            suggestion="Add package metadata and a documented supported Python version.",
        )

    if pyproject.exists():
        try:
            data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError) as exc:
            return Finding(
                "metadata",
                "Python project metadata",
                Status.ERROR,
                f"pyproject.toml could not be read: {exc}.",
                evidence="pyproject.toml",
                suggestion="Fix the TOML syntax so tools can install the project.",
            )
        project = data.get("project", {})
        if not isinstance(project, dict):
            project = {}
        dynamic = project.get("dynamic", [])
        if not isinstance(dynamic, list) or not all(isinstance(key, str) for key in dynamic):
            dynamic = []

        # The project name must be static, even when a backend supplies other fields.
        missing_fields = [
            field
            for field in ("name", "version", "requires-python")
            if field not in project and (field == "name" or field not in dynamic)
        ]
        if missing_fields:
            return Finding(
                "metadata",
                "Python project metadata",
                Status.WARN,
                "pyproject.toml exists but omits recommended project fields.",
                evidence=", ".join(missing_fields),
                suggestion="Declare the project name, version, and supported Python version.",
            )
    return Finding(
        "metadata",
        "Python project metadata",
        Status.PASS,
        "Python project metadata is present.",
        evidence=_existing_names(path, ("pyproject.toml", "setup.cfg", "setup.py")),
    )


def check_tests(path: Path) -> Finding:
    test_dir = _first_existing(path, "tests", "test")
    config_files = ("pytest.ini", "tox.ini", "setup.cfg")
    has_config = any((path / name).exists() for name in config_files)
    pyproject = path / "pyproject.toml"
    if pyproject.exists():
        pyproject_text = pyproject.read_text(encoding="utf-8", errors="replace")
        has_config = has_config or any(section in pyproject_text for section in ("[tool.pytest", "[tool.tox"))
    if test_dir is None and not has_config:
        return Finding(
            "tests",
            "Test entry point",
            Status.WARN,
            "No tests directory or common test configuration was found.",
            suggestion="Add a small test suite and document the command contributors should run.",
        )
    return Finding(
        "tests",
        "Test entry point",
        Status.PASS,
        "A test directory or common test configuration is present.",
        evidence=_existing_names(path, ("tests", "test", "pyproject.toml", *config_files)),
    )


def check_ci(path: Path) -> Finding:
    workflow_dir = path / ".github" / "workflows"
    if not workflow_dir.is_dir():
        return Finding(
            "ci",
            "Continuous integration",
            Status.WARN,
            "No GitHub Actions workflow directory was found.",
            suggestion="Add a workflow that installs the project and runs its tests.",
        )
    workflows = sorted(file.name for file in workflow_dir.iterdir() if file.suffix in {".yml", ".yaml"})
    if not workflows:
        return Finding(
            "ci",
            "Continuous integration",
            Status.WARN,
            "The GitHub Actions directory contains no workflow files.",
            evidence=str(workflow_dir.relative_to(path)),
            suggestion="Add a workflow that installs the project and runs its tests.",
        )
    return Finding(
        "ci",
        "Continuous integration",
        Status.PASS,
        "GitHub Actions workflow files are present.",
        evidence=", ".join(workflows),
    )


def check_links(path: Path) -> Finding:
    documents = [file for file in (path / "README.md", path / "CONTRIBUTING.md") if file.exists()]
    broken: list[str] = []
    for document in documents:
        text = document.read_text(encoding="utf-8", errors="replace")
        for line_number, line in enumerate(text.splitlines(), start=1):
            for target in _MARKDOWN_LINK.findall(line):
                target = target.strip()
                if _is_external_link(target):
                    continue
                relative_target = target.split("#", 1)[0].split("?", 1)[0]
                if not relative_target:
                    continue
                resolved = (document.parent / relative_target).resolve()
                try:
                    resolved.relative_to(path.resolve())
                except ValueError:
                    broken.append(f"{document.name}:{line_number} -> {target} (outside repository)")
                    continue
                if not resolved.exists():
                    broken.append(f"{document.name}:{line_number} -> {target}")
    if broken:
        return Finding(
            "links",
            "Documentation links",
            Status.ERROR,
            "Broken relative documentation links were found.",
            evidence="; ".join(broken),
            suggestion="Fix or remove links that point to missing files.",
        )
    return Finding(
        "links",
        "Documentation links",
        Status.PASS,
        "Relative links in the checked documents resolve to existing files.",
    )


def check_sensitive_files(path: Path) -> Finding:
    matches: list[str] = []
    for file in _iter_files(path):
        if file.name in _SENSITIVE_NAMES or file.suffix.lower() in _SENSITIVE_SUFFIXES:
            matches.append(str(file.relative_to(path)))
    if matches:
        return Finding(
            "sensitive-files",
            "Sensitive-looking filenames",
            Status.WARN,
            "Sensitive-looking filenames are present in the repository tree.",
            evidence=", ".join(sorted(matches)[:10]),
            suggestion="Confirm that these files contain no secrets and are excluded from version control.",
        )
    return Finding(
        "sensitive-files",
        "Sensitive-looking filenames",
        Status.PASS,
        "No common secret-like filenames were found.",
    )


def _first_existing(path: Path, *names: str) -> Path | None:
    for name in names:
        candidate = path / name
        if candidate.exists():
            return candidate
    return None


def _existing_names(path: Path, names: Iterable[str]) -> str:
    return ", ".join(name for name in names if (path / name).exists())


def _iter_files(path: Path):
    for item in path.rglob("*"):
        if any(part in _EXCLUDED_DIRS for part in item.parts):
            continue
        if item.is_file():
            yield item


def _is_external_link(target: str) -> bool:
    return target.startswith(("http://", "https://", "mailto:", "#"))
