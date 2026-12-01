from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Any


class Status(StrEnum):
    PASS = "pass"
    WARN = "warn"
    ERROR = "error"
    SKIP = "skip"


@dataclass(frozen=True)
class Finding:
    check_id: str
    title: str
    status: Status
    message: str
    evidence: str | None = None
    suggestion: str | None = None

    def as_dict(self) -> dict[str, Any]:
        value = asdict(self)
        value["status"] = self.status.value
        return value


@dataclass(frozen=True)
class Report:
    repository: str
    findings: tuple[Finding, ...]

    @property
    def counts(self) -> dict[str, int]:
        counts = {status.value: 0 for status in Status}
        for finding in self.findings:
            counts[finding.status.value] += 1
        return counts

    @property
    def has_errors(self) -> bool:
        return any(finding.status is Status.ERROR for finding in self.findings)

    def as_dict(self) -> dict[str, Any]:
        return {
            "repository": self.repository,
            "summary": self.counts,
            "findings": [finding.as_dict() for finding in self.findings],
        }
