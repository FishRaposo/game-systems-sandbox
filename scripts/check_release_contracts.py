"""Fail CI when tracked operational files contain release-blocking references."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from typing import Iterable

PROJECT_ROOT = Path(__file__).resolve().parents[1]
# A documented subset of the tracked-file scan: these are the primary release
# entry points, while ``tracked_files`` deliberately covers source, config, and docs.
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
PROVENANCE_PATHS = {"THIRD_PARTY_NOTICES.md"}
TEST_FIXTURE_PREFIXES = ("tests/",)
_GIT_DEPENDENCY = re.compile(
    r"(?:git\+(?:https|ssh|file)://|\bgit://|\bgit@[^\s/:]+:|https?://[^\s\"']+\.git(?:[#?]|\b))",
    re.IGNORECASE,
)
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


def is_excluded(relative_path: Path) -> bool:
    """Exclude only deliberate test fixtures and third-party provenance."""
    normalized = relative_path.as_posix()
    return normalized in PROVENANCE_PATHS or normalized.startswith(
        TEST_FIXTURE_PREFIXES
    )


def tracked_files(root: Path = PROJECT_ROOT) -> list[Path]:
    """Return every tracked UTF-8 candidate except explicit exclusions."""
    result = subprocess.run(
        ["git", "ls-files"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    paths = [Path(line) for line in result.stdout.splitlines()]
    return [root / path for path in paths if not is_excluded(path)]


def main() -> int:
    findings = scan_files(tracked_files())
    if findings:
        print("Release contract scan failed:", file=sys.stderr)
        print("\n".join(f"- {finding}" for finding in findings), file=sys.stderr)
        return 1
    print("Release contract scan passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
