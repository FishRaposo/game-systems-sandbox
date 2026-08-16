"""Dependency-free verifier for a Game Systems Sandbox evidence bundle."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

REQUIRED_FILES = {"manifest.json", "report.json", "report.md", "checksums.sha256"}
REQUIRED_SIMULATORS = {
    "balance",
    "combat",
    "economy",
    "loot",
    "monte-carlo",
    "xp",
}
REQUIRED_COMPATIBILITY = {
    "api",
    "bridge_errors",
    "celery",
    "frontend_fixtures",
    "history",
    "presets",
    "telemetry",
}
REQUIRED_NORMALIZATION = {
    "durations",
    "environment",
    "ids",
    "paths",
    "provider_output",
    "secrets",
    "timestamps",
}
DEFAULT_OUTPUT = (
    Path(__file__).resolve().parents[1]
    / "artifacts"
    / "portfolio"
    / "game-systems-sandbox-evidence"
)


class EvidenceVerificationError(ValueError):
    """Raised when evidence is incomplete, altered, or non-canonical."""


def _canonical_bytes(value: Any) -> bytes:
    rendered = json.dumps(
        _normalize_newlines(value),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    return rendered.encode("utf-8") + b"\n"


def _normalize_newlines(value: Any) -> Any:
    if isinstance(value, str):
        return value.replace("\r\n", "\n").replace("\r", "\n")
    if isinstance(value, dict):
        return {name: _normalize_newlines(item) for name, item in value.items()}
    if isinstance(value, list):
        return [_normalize_newlines(item) for item in value]
    return value


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _read_canonical_json(path: Path) -> dict[str, Any]:
    raw = path.read_bytes()
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise EvidenceVerificationError(f"malformed JSON: {path.name}") from exc
    if not isinstance(parsed, dict):
        raise EvidenceVerificationError(f"malformed JSON: {path.name}")
    if raw != _canonical_bytes(parsed):
        raise EvidenceVerificationError(f"non-canonical JSON: {path.name}")
    return parsed


def _read_checksums(path: Path) -> dict[str, str]:
    entries: dict[str, str] = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError as exc:
        raise EvidenceVerificationError("malformed checksums") from exc
    if not lines or path.read_bytes() != ("\n".join(lines) + "\n").encode("utf-8"):
        raise EvidenceVerificationError("non-canonical checksums")
    for line in lines:
        parts = line.split("  ")
        if (
            len(parts) != 2
            or len(parts[0]) != 64
            or any(char not in "0123456789abcdef" for char in parts[0])
        ):
            raise EvidenceVerificationError("malformed checksums")
        digest, name = parts
        if name in entries:
            raise EvidenceVerificationError("malformed checksums")
        entries[name] = digest
    if set(entries) != {"manifest.json", "report.json", "report.md"}:
        raise EvidenceVerificationError("malformed checksums")
    if lines != sorted(lines, key=lambda line: line.split("  ")[1]):
        raise EvidenceVerificationError("non-canonical checksums")
    return entries


def _markdown_report(report: dict[str, Any]) -> bytes:
    simulator_names = ", ".join(sorted(report["simulators"]))
    compatibility_names = ", ".join(sorted(report["compatibility"]))
    lines = [
        "# Game Systems Sandbox evidence",
        "",
        (
            "Deterministic offline portfolio evidence. Values are normalized before "
            "hashing."
        ),
        "",
        f"- Reproducibility hash: `{report['reproducibility_hash']}`",
        f"- TypeScript simulators: {simulator_names}",
        f"- Compatibility coverage: {compatibility_names}",
        (
            "- Network, credentials, PostgreSQL, Redis, and worker processes are "
            "not required."
        ),
        "",
    ]
    return "\n".join(lines).encode("utf-8")


def _semantic_error(kind: str, detail: str) -> EvidenceVerificationError:
    return EvidenceVerificationError(f"semantic {kind} error: {detail}")


def _require_exact_keys(value: Any, expected: set[str], kind: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise _semantic_error(kind, "must be an object")
    if set(value) != expected:
        raise _semantic_error(kind, f"keys must be {sorted(expected)}")
    return value


def _validate_manifest(manifest: dict[str, Any]) -> None:
    _require_exact_keys(
        manifest,
        {"files", "format_version", "reproducibility_hash"},
        "manifest",
    )
    if manifest["format_version"] != 1:
        raise _semantic_error("manifest", "format_version must be 1")
    if not isinstance(manifest["reproducibility_hash"], str):
        raise _semantic_error("manifest", "reproducibility_hash must be a string")
    files = _require_exact_keys(
        manifest["files"], {"report.json", "report.md"}, "manifest"
    )
    if not all(
        isinstance(digest, str) and len(digest) == 64 for digest in files.values()
    ):
        raise _semantic_error("manifest", "file digests must be SHA-256 strings")


def _validate_report(report: dict[str, Any]) -> None:
    _require_exact_keys(
        report,
        {
            "compatibility",
            "format_version",
            "normalization",
            "reproducibility_hash",
            "simulators",
        },
        "report",
    )
    if report["format_version"] != 1:
        raise _semantic_error("report", "format_version must be 1")
    if not isinstance(report["reproducibility_hash"], str):
        raise _semantic_error("report", "reproducibility_hash must be a string")
    simulators = _require_exact_keys(
        report["simulators"], REQUIRED_SIMULATORS, "report"
    )
    compatibility = _require_exact_keys(
        report["compatibility"], REQUIRED_COMPATIBILITY, "report"
    )
    _require_exact_keys(report["normalization"], REQUIRED_NORMALIZATION, "report")
    if not all(isinstance(result, dict) for result in simulators.values()):
        raise _semantic_error("report", "simulator results must be objects")
    if not all(isinstance(result, dict) for result in compatibility.values()):
        raise _semantic_error("report", "compatibility results must be objects")


def _verify_layout(root: Path) -> None:
    if not root.is_dir():
        raise EvidenceVerificationError("missing required file: evidence directory")
    actual = {path.name for path in root.iterdir() if path.is_file()}
    missing = REQUIRED_FILES - actual
    if missing:
        raise EvidenceVerificationError(f"missing required file: {sorted(missing)[0]}")
    extra = actual - REQUIRED_FILES
    if extra:
        raise EvidenceVerificationError(f"unexpected file: {sorted(extra)[0]}")
    if any(path.is_dir() for path in root.iterdir()):
        raise EvidenceVerificationError("unexpected file: nested directory")


def _verify_file_checksums(root: Path, checksums: dict[str, str]) -> None:
    for name, expected in checksums.items():
        if _sha256((root / name).read_bytes()) != expected:
            raise EvidenceVerificationError(f"checksum mismatch: {name}")


def _verify_report_contract(
    manifest: dict[str, Any], report: dict[str, Any], checksums: dict[str, str]
) -> str:
    if manifest.get("files") != {
        "report.json": checksums["report.json"],
        "report.md": checksums["report.md"],
    }:
        raise EvidenceVerificationError("checksum mismatch: manifest.json")
    reproducibility_hash = report.get("reproducibility_hash")
    if not isinstance(reproducibility_hash, str):
        raise EvidenceVerificationError("malformed JSON: report.json")
    report_without_hash = dict(report)
    report_without_hash.pop("reproducibility_hash")
    if _sha256(_canonical_bytes(report_without_hash)) != reproducibility_hash:
        raise EvidenceVerificationError("checksum mismatch: reproducibility_hash")
    if manifest.get("reproducibility_hash") != reproducibility_hash:
        raise EvidenceVerificationError("checksum mismatch: manifest.json")
    return reproducibility_hash


def verify_bundle(bundle: Path | str = DEFAULT_OUTPUT) -> str:
    """Verify all files and return the canonical report's reproducibility hash."""
    root = Path(bundle)
    _verify_layout(root)
    manifest = _read_canonical_json(root / "manifest.json")
    report = _read_canonical_json(root / "report.json")
    _validate_manifest(manifest)
    _validate_report(report)
    checksums = _read_checksums(root / "checksums.sha256")
    _verify_file_checksums(root, checksums)
    markdown = (root / "report.md").read_bytes()
    if markdown != _markdown_report(report):
        raise EvidenceVerificationError("non-canonical Markdown: report.md")
    return _verify_report_contract(manifest, report, checksums)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", nargs="?", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    print(verify_bundle(args.bundle))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
