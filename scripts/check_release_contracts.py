"""Fail CI when tracked operational files contain release-blocking references."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Iterable

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OPERATIONAL_PATHS = (
    ".github/workflows/ci.yml",
    "Makefile",
    "docker-compose.yml",
    "frontend/Dockerfile",
    "package.json",
    "frontend/package.json",
    "pyproject.toml",
    "requirements.txt",
)
_GIT_DEPENDENCY = re.compile(r"git\+(?:https|ssh|file)://", re.IGNORECASE)
_SIBLING_INSTALL = re.compile(r"(?:-e|--editable)\s+['\"]?\.\.[\\/]", re.IGNORECASE)
_RETIRED_CORE = re.compile(r"(?:operator-)?shared[-_]core", re.IGNORECASE)
_AWS_ACCESS_KEY = re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b")
_GITHUB_TOKEN = re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b")
_OPENAI_KEY = re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b")


def scan_files(paths: Iterable[Path]) -> list[str]:
    """Return actionable release findings for UTF-8 text files."""
    findings: list[str] = []
    for path in paths:
        try:
            contents = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        if _GIT_DEPENDENCY.search(contents):
            findings.append(f"{path}: Git dependency reference")
        if _SIBLING_INSTALL.search(contents):
            findings.append(f"{path}: sibling editable install")
        if _RETIRED_CORE.search(contents):
            findings.append(f"{path}: retired external-core reference")
        if any(
            pattern.search(contents)
            for pattern in (_AWS_ACCESS_KEY, _GITHUB_TOKEN, _OPENAI_KEY)
        ):
            findings.append(f"{path}: credential-like token")
    return findings


def operational_files(root: Path = PROJECT_ROOT) -> list[Path]:
    """Return the configured CI, Docker, and install surfaces."""
    return [root / relative for relative in OPERATIONAL_PATHS]


def main() -> int:
    findings = scan_files(operational_files())
    if findings:
        print("Release contract scan failed:", file=sys.stderr)
        print("\n".join(f"- {finding}" for finding in findings), file=sys.stderr)
        return 1
    print("Release contract scan passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
