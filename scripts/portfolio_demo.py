"""Generate a deterministic, offline portfolio evidence bundle.

The bundle intentionally records normalized simulator and compatibility results,
not machine-specific timing, paths, credentials, or provider responses.  Run it
directly with ``python scripts/portfolio_demo.py``; no service needs to be running.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib
import json
import os
import shutil
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

DEFAULT_OUTPUT = (
    PROJECT_ROOT / "artifacts" / "portfolio" / "game-systems-sandbox-evidence"
)
FRONTEND_CONTRACT_FIXTURE = (
    PROJECT_ROOT / "tests" / "fixtures" / "golden" / "frontend-mock-data-contract.json"
)
REQUIRED_FILES = ("manifest.json", "report.json", "report.md", "checksums.sha256")
OFFLINE_EVIDENCE_ENV = {
    "TSX_COMMAND": "",
    "SIM_TIMEOUT_SECONDS": "30",
    "DATABASE_URL": "sqlite:///:memory:",
    "PRESETS_DIR": str(PROJECT_ROOT / "configs"),
    "CELERY_BROKER_URL": "memory://",
    "CELERY_RESULT_BACKEND": "cache+memory://",
    "CELERY_TASK_ALWAYS_EAGER": "true",
    "CELERY_TASK_EAGER_PROPAGATES": "true",
    "REDIS_ENABLED": "false",
    "REDIS_URL": "redis://127.0.0.1:6379/0",
    "TELEMETRY_ENABLED": "false",
    "TELEMETRY_ENDPOINT": "http://127.0.0.1:8000",
    "OPENAI_API_KEY": "",
    "ANTHROPIC_API_KEY": "",
    "GITHUB_TOKEN": "",
}
SENSITIVE_KEY_PARTS = (
    "authorization",
    "credential",
    "password",
    "secret",
    "token",
    "api_key",
)


def canonical_bytes(value: Any) -> bytes:
    """Serialize JSON canonically: sorted, compact UTF-8 with an LF terminator."""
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


def sha256_hex(content: bytes) -> str:
    """Return a lowercase SHA-256 digest for canonical evidence bytes."""
    return hashlib.sha256(content).hexdigest()


@contextmanager
def _offline_evidence_environment():
    """Temporarily force the evidence process onto its credential-free mode.

    Celery is masked alongside the credential-free environment so the bundle
    records the default offline task registry whether or not the optional
    ``workers`` extra happens to be installed on the generating machine.
    """
    original = {key: os.environ.get(key) for key in OFFLINE_EVIDENCE_ENV}
    os.environ.update(OFFLINE_EVIDENCE_ENV)
    masked = {name: sys.modules.pop(name, None) for name in ("celery",)}
    sys.modules["celery"] = None  # type: ignore[assignment]  # import blocker
    try:
        yield
    finally:
        sys.modules.pop("celery", None)
        sys.modules.update({k: v for k, v in masked.items() if v is not None})
        for key, value in original.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def normalize_evidence(value: Any, key: str = "") -> Any:
    """Recursively redact secrets and replace machine-volatile evidence values."""
    lowered = key.lower()
    if any(part in lowered for part in SENSITIVE_KEY_PARTS):
        return "[REDACTED]"
    if lowered in {"environment", "env"}:
        return "[NORMALIZED ENVIRONMENT]"
    if "provider" in lowered and ("output" in lowered or "response" in lowered):
        return "[NORMALIZED PROVIDER OUTPUT]"
    if lowered.endswith(("_at", "_timestamp")) or lowered in {"timestamp", "created"}:
        return "[NORMALIZED TIMESTAMP]"
    if "duration" in lowered or lowered.endswith(("_ms", "_seconds")):
        return "[NORMALIZED DURATION]"
    if "path" in lowered or lowered in {"cwd", "directory", "dir", "file"}:
        return "[NORMALIZED PATH]"
    if lowered == "id" or lowered.endswith("_id"):
        return "[NORMALIZED ID]"
    if isinstance(value, dict):
        return {
            name: normalize_evidence(item, name) for name, item in sorted(value.items())
        }
    if isinstance(value, list):
        return [normalize_evidence(item, key) for item in value]
    return value


def _fixtures() -> dict[str, dict[str, Any]]:
    fighter_a = {
        "name": "Astra",
        "hp": 150,
        "attack": 28,
        "defense": 6,
        "critRate": 0.2,
        "dodgeRate": 0.1,
    }
    fighter_b = {
        "name": "Brim",
        "hp": 170,
        "attack": 24,
        "defense": 9,
        "critRate": 0.1,
        "dodgeRate": 0.05,
    }
    return {
        "combat": {"attacker": fighter_a, "defender": fighter_b, "seed": 101},
        "loot": {
            "table": [{"id": "coin", "chance": 0.6}, {"id": "potion", "chance": 0.3}],
            "rolls": 72,
            "seed": 102,
        },
        "xp": {"level": 10, "base": 100, "exponent": 1.5, "maxLevel": 12},
        "monte-carlo": {
            "f1": fighter_a,
            "f2": fighter_b,
            "iterations": 32,
            "seed": 103,
        },
        "economy": {
            "config": {
                "players": 20,
                "startingGold": 500,
                "goldPerRound": 120,
                "flatSinkPerRound": 80,
                "taxRate": 0.04,
                "volatility": 0.05,
                "goodsSupply": 2000,
            },
            "rounds": 6,
            "seed": 104,
        },
        "balance": {
            "a": {"label": "baseline", "f1": fighter_a, "f2": fighter_b},
            "b": {
                "label": "buffed-astra",
                "f1": {**fighter_a, "attack": 31},
                "f2": fighter_b,
            },
            "iterations": 32,
            "seed": 105,
        },
    }


def _simulator_results() -> dict[str, Any]:
    from src import bridge

    return {
        kind: bridge.run_simulator(kind, payload)
        for kind, payload in _fixtures().items()
    }


def _api_evidence() -> dict[str, Any]:
    from fastapi.testclient import TestClient

    from src import main
    from src.errors import ExternalServiceError

    original_probe, original_telemetry = main.probe_database, main.telemetry.enabled
    main.probe_database = lambda *_args, **_kwargs: False
    main.telemetry.enabled = False
    try:
        with TestClient(main.app) as client:
            success = client.post("/simulate/combat", json=_fixtures()["combat"])
            monte_carlo = client.post(
                "/simulate/monte-carlo", json=_fixtures()["monte-carlo"]
            )
            if monte_carlo.status_code != 200:
                raise AssertionError(
                    f"Monte Carlo API returned {monte_carlo.status_code}, expected 200"
                )
            monte_carlo_payload = monte_carlo.json()
            required_monte_carlo_keys = {
                "avg_rounds",
                "draws",
                "f1_wins",
                "f2_wins",
                "iterations",
                "seed",
                "win_rate_f1",
            }
            if (
                not isinstance(monte_carlo_payload, dict)
                or set(monte_carlo_payload) != required_monte_carlo_keys
                or not all(
                    isinstance(monte_carlo_payload[key], (int, float))
                    and not isinstance(monte_carlo_payload[key], bool)
                    for key in required_monte_carlo_keys
                )
                or monte_carlo_payload["iterations"] <= 0
            ):
                raise AssertionError(
                    "Monte Carlo API returned an invalid response shape"
                )
            preset_list = client.get("/presets")
            preset_lookup = client.get("/presets/common_loot_table")
            config_import = client.post(
                "/config/import", json={"config": preset_lookup.json()}
            )
            runs = client.get("/runs")
            with patch.object(
                main.bridge,
                "simulate_combat",
                side_effect=ExternalServiceError("offline runner failure"),
            ):
                mapped_error = client.post(
                    "/simulate/combat", json=_fixtures()["combat"]
                )
            validation_error = client.post("/simulate/combat", json={})
    finally:
        main.probe_database, main.telemetry.enabled = original_probe, original_telemetry
    return {
        "combat_response_status": success.status_code,
        "monte_carlo_iterations": monte_carlo_payload["iterations"],
        "monte_carlo_response_keys": sorted(monte_carlo_payload),
        "monte_carlo_response_status": monte_carlo.status_code,
        "preset_list_status": preset_list.status_code,
        "preset_lookup_status": preset_lookup.status_code,
        "config_import_status": config_import.status_code,
        "runs_status": runs.status_code,
        "telemetry_disabled": True,
        "external_service_error": {
            "status": mapped_error.status_code,
            "error": mapped_error.json().get("error"),
        },
        "validation_error_status": validation_error.status_code,
    }


def _bridge_error_evidence() -> dict[str, str]:
    """Exercise the bridge's two public error classes without any network call."""
    from src import bridge
    from src.errors import ExternalServiceError, ValidationError

    try:
        bridge.run_simulator("not-a-simulator", {})
    except ValidationError as error:
        unknown_simulator = error.code
    else:  # pragma: no cover - protects the evidence contract if dispatch changes.
        raise AssertionError("Unknown simulator did not raise ValidationError")
    try:
        bridge.run_ts_script("not-a-runner.ts", {})
    except ExternalServiceError as error:
        missing_runner = error.code
    else:  # pragma: no cover - protects the evidence contract if runner lookup changes.
        raise AssertionError("Missing runner did not raise ExternalServiceError")
    return {"unknown_simulator": unknown_simulator, "missing_runner": missing_runner}


def _offline_worker():
    """Reload the worker after the fixed offline environment has been applied."""
    return importlib.reload(importlib.import_module("src.worker"))


def _celery_evidence(worker: Any) -> dict[str, Any]:
    payload = _fixtures()["monte-carlo"]
    task = worker.simulate_monte_carlo_batch
    if hasattr(task, "delay"):
        result = task.delay(payload["f1"], payload["f2"], iterations=8, seed=106).get(
            timeout=30
        )
        dispatch_mode = "eager-delay"
    else:
        result = task(payload["f1"], payload["f2"], iterations=8, seed=106)
        dispatch_mode = "offline-registry-direct"
    celery_config = worker.celery_app.conf
    return {
        "always_eager": bool(celery_config.task_always_eager),
        "app_name": worker.celery_app.main,
        "dispatch_mode": dispatch_mode,
        "eager_propagates": bool(celery_config.task_eager_propagates),
        "eager_task_invoked": True,
        "result_iterations": result["iterations"],
    }


def _frontend_fixture_evidence() -> dict[str, Any]:
    try:
        contract = json.loads(FRONTEND_CONTRACT_FIXTURE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise AssertionError("Frontend fixture contract is malformed") from error
    if not isinstance(contract, dict) or set(contract) != {
        "format_version",
        "module",
        "required_exports",
        "test_describe",
        "test_file",
    }:
        raise AssertionError("Frontend fixture contract has an invalid schema")
    required_exports = contract["required_exports"]
    if (
        contract["format_version"] != 1
        or not isinstance(contract["module"], str)
        or not isinstance(contract["test_file"], str)
        or not isinstance(contract["test_describe"], str)
        or not isinstance(required_exports, list)
        or not required_exports
        or not all(isinstance(name, str) and name for name in required_exports)
    ):
        raise AssertionError("Frontend fixture contract has invalid values")
    module = (PROJECT_ROOT / contract["module"]).read_text(encoding="utf-8")
    test_contract = (PROJECT_ROOT / contract["test_file"]).read_text(encoding="utf-8")
    missing = [name for name in required_exports if f"{name}" not in module]
    if missing or contract["test_describe"] not in test_contract:
        raise AssertionError(f"Frontend fixture contract is incomplete: {missing}")
    return {
        "fixture_schema_assertion": "passed",
        "required_exports": required_exports,
        "runtime": "static-contract-validated",
    }


def _compatibility_results() -> dict[str, Any]:
    from src import db
    from src.config import AppConfig
    from src.presets import PresetStore, export_config, import_config
    from src.telemetry import TelemetryEmitter

    store = PresetStore(PROJECT_ROOT / "configs")
    preset = store.get_preset("common_loot_table")
    round_trip = import_config(export_config(preset))

    original_available, original_manager = db.db_available, db._db_manager
    try:
        db.db_available = False
        db._db_manager = None
        memory_history = db.RunHistory()
        memory_history.record("evidence", {"seed": 1})
        in_memory_count = len(memory_history.recent())
        with tempfile.TemporaryDirectory() as temporary:
            sqlite_config = AppConfig(
                DATABASE_URL=f"sqlite:///{Path(temporary) / 'history.db'}"
            )
            db._db_manager = None
            try:
                sqlite_available = db.probe_database(sqlite_config)
                sqlite_history = db.RunHistory(sqlite_config)
                sqlite_history.record("evidence", {"seed": 1})
                sqlite_count = len(sqlite_history.recent())
            finally:
                manager = db._db_manager
                if manager is not None and manager.engine is not None:
                    manager.engine.dispose()
    finally:
        db.db_available = original_available
        db._db_manager = original_manager

    telemetry_delivered = asyncio.run(
        TelemetryEmitter("http://not-used.invalid", enabled=False).emit("evidence")
    )
    worker = _offline_worker()
    return {
        "api": _api_evidence(),
        "bridge_errors": _bridge_error_evidence(),
        "presets": {
            "count": len(store.list_presets()),
            "round_trip_name": round_trip["name"],
            "round_trip_kind": round_trip["kind"],
        },
        "history": {
            "in_memory_records": in_memory_count,
            "sqlite_available": sqlite_available,
            "sqlite_records": sqlite_count,
        },
        "telemetry": {"disabled_delivery": telemetry_delivered},
        "celery": _celery_evidence(worker),
        "frontend_fixtures": _frontend_fixture_evidence(),
    }


def _markdown_report(report: dict[str, Any]) -> str:
    simulator_names = ", ".join(sorted(report["simulators"]))
    compatibility_names = ", ".join(sorted(report["compatibility"]))
    return "\n".join(
        [
            "# Game Systems Sandbox evidence",
            "",
            (
                "Deterministic offline portfolio evidence. Values are normalized "
                "before hashing."
            ),
            "",
            f"- Reproducibility hash: `{report['reproducibility_hash']}`",
            f"- TypeScript simulators: {simulator_names}",
            f"- Compatibility coverage: {compatibility_names}",
            (
                "- Network, credentials, PostgreSQL, Redis, and worker processes "
                "are not required."
            ),
            "",
        ]
    )


def _build_report() -> dict[str, Any]:
    report = normalize_evidence(
        {
            "format_version": 1,
            "simulators": _simulator_results(),
            "compatibility": _compatibility_results(),
            "normalization": {
                "timestamps": "normalized",
                "ids": "normalized",
                "paths": "normalized",
                "durations": "normalized",
                "environment": "normalized",
                "secrets": "redacted",
                "provider_output": "normalized",
            },
        }
    )
    report["reproducibility_hash"] = sha256_hex(canonical_bytes(report))
    return report


def generate_bundle(output: Path | str = DEFAULT_OUTPUT) -> Path:
    """Write a fresh, strictly canonical evidence bundle and return its directory."""
    destination = Path(output)
    resolved_destination = destination.resolve()
    if resolved_destination == DEFAULT_OUTPUT.resolve():
        if destination.exists():
            shutil.rmtree(destination)
        destination.mkdir(parents=True, exist_ok=True)
    elif destination.exists() and any(destination.iterdir()):
        raise ValueError("Refusing to delete a non-empty custom output directory")
    else:
        destination.mkdir(parents=True, exist_ok=True)

    with _offline_evidence_environment():
        report = _build_report()
    report_bytes = canonical_bytes(report)
    markdown_bytes = (
        _markdown_report(report)
        .replace("\r\n", "\n")
        .replace("\r", "\n")
        .encode("utf-8")
    )
    checksums = {
        "report.json": sha256_hex(report_bytes),
        "report.md": sha256_hex(markdown_bytes),
    }
    manifest = {
        "format_version": 1,
        "reproducibility_hash": report["reproducibility_hash"],
        "files": checksums,
    }
    manifest_bytes = canonical_bytes(manifest)
    checksum_text = (
        "\n".join(
            f"{digest}  {name}"
            for name, digest in sorted(
                {**checksums, "manifest.json": sha256_hex(manifest_bytes)}.items()
            )
        )
        + "\n"
    )

    (destination / "report.json").write_bytes(report_bytes)
    (destination / "report.md").write_bytes(markdown_bytes)
    (destination / "manifest.json").write_bytes(manifest_bytes)
    (destination / "checksums.sha256").write_text(
        checksum_text, encoding="utf-8", newline="\n"
    )
    return destination


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=DEFAULT_OUTPUT, help="evidence bundle directory"
    )
    args = parser.parse_args()
    bundle = generate_bundle(args.output)
    print(bundle)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
