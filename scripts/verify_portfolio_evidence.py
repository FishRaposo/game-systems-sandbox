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


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _require_type(value: Any, expected: type, kind: str, detail: str) -> None:
    if not isinstance(value, expected):
        raise _semantic_error(kind, f"{detail} must be a {expected.__name__}")


def _require_number(value: Any, kind: str, detail: str) -> None:
    if not _is_number(value):
        raise _semantic_error(kind, f"{detail} must be a number")


def _validate_monte_carlo(value: Any, kind: str) -> None:
    result = _require_exact_keys(
        value,
        {
            "avg_rounds",
            "draws",
            "f1_wins",
            "f2_wins",
            "iterations",
            "seed",
            "win_rate_f1",
        },
        kind,
    )
    for name in result:
        _require_number(result[name], kind, name)
    if result["iterations"] <= 0:
        raise _semantic_error(kind, "iterations must be positive")


def _validate_simulators(simulators: dict[str, Any]) -> None:  # noqa: C901
    _validate_monte_carlo(simulators["monte-carlo"], "report simulator monte-carlo")
    combat = _require_exact_keys(
        simulators["combat"],
        {"defenderHp", "detail", "result", "seed"},
        "report simulator combat",
    )
    _require_type(combat["result"], str, "report simulator combat", "result")
    _require_number(combat["defenderHp"], "report simulator combat", "defenderHp")
    _require_number(combat["seed"], "report simulator combat", "seed")
    _require_exact_keys(
        combat["detail"],
        {"attacker", "crit", "damage", "defender", "defenderHp", "dodged", "log"},
        "report simulator combat",
    )

    loot = _require_exact_keys(
        simulators["loot"], {"distribution", "seed"}, "report simulator loot"
    )
    _require_number(loot["seed"], "report simulator loot", "seed")
    distribution = _require_exact_keys(
        loot["distribution"],
        {"counts", "rates", "rolls", "seed"},
        "report simulator loot",
    )
    _require_type(distribution["counts"], dict, "report simulator loot", "counts")
    _require_type(distribution["rates"], dict, "report simulator loot", "rates")
    _require_number(distribution["rolls"], "report simulator loot", "rolls")
    _require_number(distribution["seed"], "report simulator loot", "seed")

    xp = _require_exact_keys(
        simulators["xp"], {"curve", "level", "threshold"}, "report simulator xp"
    )
    _require_type(xp["curve"], list, "report simulator xp", "curve")
    if not xp["curve"]:
        raise _semantic_error("report simulator xp", "curve must not be empty")
    for point in xp["curve"]:
        point = _require_exact_keys(
            point, {"delta", "level", "threshold"}, "report simulator xp"
        )
        for name in point:
            _require_number(point[name], "report simulator xp", name)
    _require_number(xp["level"], "report simulator xp", "level")
    _require_number(xp["threshold"], "report simulator xp", "threshold")

    economy = _require_exact_keys(
        simulators["economy"],
        {
            "finalMoneySupply",
            "finalPriceIndex",
            "netFlow",
            "rounds",
            "seed",
            "totalInflation",
        },
        "report simulator economy",
    )
    _require_type(economy["rounds"], list, "report simulator economy", "rounds")
    if not economy["rounds"]:
        raise _semantic_error("report simulator economy", "rounds must not be empty")
    for name in {
        "finalMoneySupply",
        "finalPriceIndex",
        "netFlow",
        "seed",
        "totalInflation",
    }:
        _require_number(economy[name], "report simulator economy", name)
    for round_result in economy["rounds"]:
        round_result = _require_exact_keys(
            round_result,
            {
                "avgWealth",
                "burned",
                "inflation",
                "minted",
                "moneySupply",
                "priceIndex",
                "round",
            },
            "report simulator economy",
        )
        for name in round_result:
            _require_number(round_result[name], "report simulator economy", name)

    balance = _require_exact_keys(
        simulators["balance"],
        {"a", "b", "diff", "iterations", "seed", "verdict"},
        "report simulator balance",
    )
    for name in {"iterations", "seed"}:
        _require_number(balance[name], "report simulator balance", name)
    _require_type(balance["verdict"], str, "report simulator balance", "verdict")
    for side in {"a", "b"}:
        item = _require_exact_keys(
            balance[side], {"label", "result"}, "report simulator balance"
        )
        _require_type(item["label"], str, "report simulator balance", "label")
        result = _require_exact_keys(
            item["result"],
            {
                "avgRounds",
                "draws",
                "f1Wins",
                "f2Wins",
                "iterations",
                "seed",
                "winRateF1",
            },
            "report simulator balance",
        )
        for name in result:
            _require_number(result[name], "report simulator balance", name)
        if result["iterations"] <= 0:
            raise _semantic_error(
                "report simulator balance", "iterations must be positive"
            )
    diff = _require_exact_keys(
        balance["diff"],
        {"avgRounds", "draws", "f1Wins", "f2Wins", "winRateF1"},
        "report simulator balance",
    )
    for name in diff:
        _require_number(diff[name], "report simulator balance", name)


def _validate_compatibility(compatibility: dict[str, Any]) -> None:
    api = _require_exact_keys(
        compatibility["api"],
        {
            "combat_response_status",
            "config_import_status",
            "external_service_error",
            "monte_carlo_iterations",
            "monte_carlo_response_keys",
            "monte_carlo_response_status",
            "preset_list_status",
            "preset_lookup_status",
            "runs_status",
            "telemetry_disabled",
            "validation_error_status",
        },
        "report compatibility api",
    )
    for name in {
        "combat_response_status",
        "config_import_status",
        "monte_carlo_iterations",
        "monte_carlo_response_status",
        "preset_list_status",
        "preset_lookup_status",
        "runs_status",
        "validation_error_status",
    }:
        _require_number(api[name], "report compatibility api", name)
    if api["monte_carlo_response_status"] != 200 or api["monte_carlo_iterations"] <= 0:
        raise _semantic_error(
            "report compatibility api", "Monte Carlo endpoint must succeed"
        )
    _require_type(
        api["telemetry_disabled"],
        bool,
        "report compatibility api",
        "telemetry_disabled",
    )
    if api["monte_carlo_response_keys"] != [
        "avg_rounds",
        "draws",
        "f1_wins",
        "f2_wins",
        "iterations",
        "seed",
        "win_rate_f1",
    ]:
        raise _semantic_error(
            "report compatibility api", "invalid Monte Carlo response keys"
        )
    external = _require_exact_keys(
        api["external_service_error"], {"error", "status"}, "report compatibility api"
    )
    _require_type(
        external["error"],
        str,
        "report compatibility api",
        "external_service_error.error",
    )
    _require_number(
        external["status"], "report compatibility api", "external_service_error.status"
    )

    bridge_errors = _require_exact_keys(
        compatibility["bridge_errors"],
        {"missing_runner", "unknown_simulator"},
        "report compatibility bridge_errors",
    )
    for name in bridge_errors:
        _require_type(
            bridge_errors[name], str, "report compatibility bridge_errors", name
        )

    presets = _require_exact_keys(
        compatibility["presets"],
        {"count", "round_trip_kind", "round_trip_name"},
        "report compatibility presets",
    )
    _require_number(presets["count"], "report compatibility presets", "count")
    _require_type(
        presets["round_trip_kind"],
        str,
        "report compatibility presets",
        "round_trip_kind",
    )
    _require_type(
        presets["round_trip_name"],
        str,
        "report compatibility presets",
        "round_trip_name",
    )

    history = _require_exact_keys(
        compatibility["history"],
        {"in_memory_records", "sqlite_available", "sqlite_records"},
        "report compatibility history",
    )
    _require_number(
        history["in_memory_records"],
        "report compatibility history",
        "in_memory_records",
    )
    _require_type(
        history["sqlite_available"],
        bool,
        "report compatibility history",
        "sqlite_available",
    )
    _require_number(
        history["sqlite_records"], "report compatibility history", "sqlite_records"
    )

    telemetry = _require_exact_keys(
        compatibility["telemetry"],
        {"disabled_delivery"},
        "report compatibility telemetry",
    )
    _require_type(
        telemetry["disabled_delivery"],
        bool,
        "report compatibility telemetry",
        "disabled_delivery",
    )

    celery = _require_exact_keys(
        compatibility["celery"],
        {
            "always_eager",
            "app_name",
            "dispatch_mode",
            "eager_propagates",
            "eager_task_invoked",
            "result_iterations",
        },
        "report compatibility celery",
    )
    for name in {"always_eager", "eager_propagates", "eager_task_invoked"}:
        _require_type(celery[name], bool, "report compatibility celery", name)
    for name in {"app_name", "dispatch_mode"}:
        _require_type(celery[name], str, "report compatibility celery", name)
    _require_number(
        celery["result_iterations"], "report compatibility celery", "result_iterations"
    )
    if not celery["always_eager"] or not celery["eager_task_invoked"]:
        raise _semantic_error(
            "report compatibility celery", "offline eager task must be invoked"
        )

    frontend = _require_exact_keys(
        compatibility["frontend_fixtures"],
        {"fixture_schema_assertion", "required_exports", "runtime"},
        "report compatibility frontend_fixtures",
    )
    _require_type(
        frontend["fixture_schema_assertion"],
        str,
        "report compatibility frontend_fixtures",
        "fixture_schema_assertion",
    )
    _require_type(
        frontend["runtime"], str, "report compatibility frontend_fixtures", "runtime"
    )
    _require_type(
        frontend["required_exports"],
        list,
        "report compatibility frontend_fixtures",
        "required_exports",
    )
    if not frontend["required_exports"] or not all(
        isinstance(name, str) for name in frontend["required_exports"]
    ):
        raise _semantic_error(
            "report compatibility frontend_fixtures",
            "required_exports must be string names",
        )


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
        isinstance(digest, str)
        and len(digest) == 64
        and all(character in "0123456789abcdef" for character in digest)
        for digest in files.values()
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
    normalization = _require_exact_keys(
        report["normalization"], REQUIRED_NORMALIZATION, "report normalization"
    )
    expected_normalization = {
        "durations": "[NORMALIZED DURATION]",
        "environment": "[NORMALIZED ENVIRONMENT]",
        "ids": "normalized",
        "paths": "[NORMALIZED PATH]",
        "provider_output": "[NORMALIZED PROVIDER OUTPUT]",
        "secrets": "[REDACTED]",
        "timestamps": "normalized",
    }
    if normalization != expected_normalization:
        raise _semantic_error(
            "report normalization", "normalization markers are invalid"
        )
    _validate_simulators(simulators)
    _validate_compatibility(compatibility)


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
