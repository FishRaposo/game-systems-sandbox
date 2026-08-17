"""Contract tests for the deterministic portfolio evidence bundle."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from scripts import portfolio_demo, verify_portfolio_evidence

GOLDEN_REPORT = (
    Path(__file__).parent / "fixtures" / "golden" / "portfolio-evidence.json"
)


def test_canonical_bytes_use_sorted_keys_compact_utf8_and_lf() -> None:
    payload = {"z": "caf\u00e9", "a": {"line": "one\r\ntwo"}}

    assert portfolio_demo.canonical_bytes(payload) == (
        b'{"a":{"line":"one\\ntwo"},"z":"caf\xc3\xa9"}\n'
    )
    assert (
        portfolio_demo.sha256_hex(portfolio_demo.canonical_bytes(payload))
        == hashlib.sha256(b'{"a":{"line":"one\\ntwo"},"z":"caf\xc3\xa9"}\n').hexdigest()
    )


def test_normalization_redacts_and_removes_volatile_values() -> None:
    normalized = portfolio_demo.normalize_evidence(
        {
            "created_at": "2026-08-15T12:30:00Z",
            "run_id": "uuid-123",
            "duration_ms": 14.2,
            "workspace_path": "C:\\Users\\vinic\\secret",
            "api_token": "top-secret",
            "authorization": "Bearer also-secret",
            "environment": {"HOME": "C:\\Users\\vinic"},
            "provider_output": {"request_id": "remote-1"},
        }
    )

    assert normalized == {
        "api_token": "[REDACTED]",
        "authorization": "[REDACTED]",
        "created_at": "[NORMALIZED TIMESTAMP]",
        "duration_ms": "[NORMALIZED DURATION]",
        "environment": "[NORMALIZED ENVIRONMENT]",
        "provider_output": "[NORMALIZED PROVIDER OUTPUT]",
        "run_id": "[NORMALIZED ID]",
        "workspace_path": "[NORMALIZED PATH]",
    }


def test_generator_matches_tracked_golden_and_exercises_required_sections(
    tmp_path: Path,
) -> None:
    bundle = portfolio_demo.generate_bundle(tmp_path / "evidence")
    report = json.loads((bundle / "report.json").read_text(encoding="utf-8"))

    assert report == json.loads(GOLDEN_REPORT.read_text(encoding="utf-8"))
    assert (bundle / "report.json").read_bytes() == GOLDEN_REPORT.read_bytes()
    assert set(report["simulators"]) == {
        "balance",
        "combat",
        "economy",
        "loot",
        "monte-carlo",
        "xp",
    }
    assert set(report["compatibility"]) == {
        "api",
        "bridge_errors",
        "celery",
        "frontend_fixtures",
        "history",
        "presets",
        "telemetry",
    }
    assert (
        verify_portfolio_evidence.verify_bundle(bundle)
        == report["reproducibility_hash"]
    )


@pytest.mark.parametrize(
    ("mutation", "expected"),
    [
        ("missing", "missing required file"),
        ("malformed", "malformed JSON"),
        ("extra", "unexpected file"),
        ("tampered", "checksum mismatch"),
        ("reordered", "non-canonical JSON"),
    ],
)
def test_verifier_rejects_invalid_bundles(
    tmp_path: Path, mutation: str, expected: str
) -> None:
    bundle = portfolio_demo.generate_bundle(tmp_path / "evidence")
    if mutation == "missing":
        (bundle / "report.md").unlink()
    elif mutation == "malformed":
        (bundle / "report.json").write_text("{not json}\n", encoding="utf-8")
    elif mutation == "extra":
        (bundle / "unexpected.txt").write_text("nope\n", encoding="utf-8")
    elif mutation == "tampered":
        (bundle / "report.md").write_text("tampered\n", encoding="utf-8")
    else:
        report = json.loads((bundle / "report.json").read_text(encoding="utf-8"))
        (bundle / "report.json").write_text(
            json.dumps(report, indent=2, sort_keys=False) + "\n", encoding="utf-8"
        )

    with pytest.raises(
        verify_portfolio_evidence.EvidenceVerificationError, match=expected
    ):
        verify_portfolio_evidence.verify_bundle(bundle)


def test_two_offline_runs_have_identical_reproducibility_hashes(tmp_path: Path) -> None:
    first = portfolio_demo.generate_bundle(tmp_path / "first")
    second = portfolio_demo.generate_bundle(tmp_path / "second")

    assert verify_portfolio_evidence.verify_bundle(
        first
    ) == verify_portfolio_evidence.verify_bundle(second)
    assert (first / "report.json").read_bytes() == (second / "report.json").read_bytes()


def test_hostile_ambient_environment_cannot_change_offline_evidence_hash(
    tmp_path: Path,
) -> None:
    hashes: list[str] = []
    for label, tsx_command in (
        ("invalid-tsx", "definitely-missing-tsx-command"),
        ("missing-tsx", None),
    ):
        script = (
            "from pathlib import Path\n"
            "from scripts import portfolio_demo, verify_portfolio_evidence\n"
            f"output = Path({str(tmp_path)!r}) / {label!r}\n"
            "for run in ('first', 'second'):\n"
            "    bundle = portfolio_demo.generate_bundle(output / run)\n"
            "    print(verify_portfolio_evidence.verify_bundle(bundle))\n"
        )
        environment = {
            **os.environ,
            "SIM_TIMEOUT_SECONDS": "1",
            "DATABASE_URL": "postgresql+psycopg://hostile:hostile@127.0.0.1:1/hostile",
            "PRESETS_DIR": str(tmp_path / "hostile-presets"),
            "REDIS_ENABLED": "true",
            "REDIS_URL": "redis://127.0.0.1:1/15",
            "TELEMETRY_ENABLED": "true",
            "TELEMETRY_ENDPOINT": "http://127.0.0.1:1",
            "CELERY_TASK_ALWAYS_EAGER": "false",
            "CELERY_TASK_EAGER_PROPAGATES": "false",
            "CELERY_BROKER_URL": "redis://untrusted.example:6379/0",
            "CELERY_RESULT_BACKEND": "redis://untrusted.example:6379/1",
            "OPENAI_API_KEY": "hostile-openai-key",
            "ANTHROPIC_API_KEY": "hostile-anthropic-key",
            "GITHUB_TOKEN": "hostile-github-token",
        }
        if tsx_command is None:
            environment.pop("TSX_COMMAND", None)
        else:
            environment["TSX_COMMAND"] = tsx_command
        result = subprocess.run(
            [sys.executable, "-c", script],
            cwd=Path(__file__).parents[1],
            env=environment,
            check=True,
            capture_output=True,
            text=True,
            timeout=90,
        )
        hashes.extend(
            line
            for line in result.stdout.splitlines()
            if len(line) == 64 and set(line) <= set("0123456789abcdef")
        )

    assert (
        hashes
        == ["c64e62c994476ffc2402fa4405f08239bbbcff8a18f7a3228b9c4b1436d4e932"] * 4
    )


def _rewrite_self_consistent_bundle(
    bundle: Path, report: dict[str, object], markdown: bytes = b"placeholder\n"
) -> None:
    report_without_hash = dict(report)
    report_without_hash.pop("reproducibility_hash", None)
    report["reproducibility_hash"] = portfolio_demo.sha256_hex(
        portfolio_demo.canonical_bytes(report_without_hash)
    )
    report_bytes = portfolio_demo.canonical_bytes(report)
    checksums = {
        "report.json": portfolio_demo.sha256_hex(report_bytes),
        "report.md": portfolio_demo.sha256_hex(markdown),
    }
    manifest = {
        "format_version": 1,
        "reproducibility_hash": report["reproducibility_hash"],
        "files": checksums,
    }
    manifest_bytes = portfolio_demo.canonical_bytes(manifest)
    checksum_lines = {
        **checksums,
        "manifest.json": portfolio_demo.sha256_hex(manifest_bytes),
    }
    (bundle / "report.json").write_bytes(report_bytes)
    (bundle / "report.md").write_bytes(markdown)
    (bundle / "manifest.json").write_bytes(manifest_bytes)
    (bundle / "checksums.sha256").write_text(
        "\n".join(
            f"{digest}  {name}" for name, digest in sorted(checksum_lines.items())
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )


@pytest.mark.parametrize(
    ("mutation", "expected"),
    [
        ("manifest_version", "semantic manifest"),
        ("manifest_unknown", "semantic manifest"),
        ("missing_simulator", "semantic report"),
        ("missing_compatibility", "semantic report"),
        ("simulator_shape", "semantic report"),
    ],
)
def test_verifier_rejects_self_consistent_semantic_contract_violations(
    tmp_path: Path, mutation: str, expected: str
) -> None:
    bundle = portfolio_demo.generate_bundle(tmp_path / "evidence")
    report = json.loads((bundle / "report.json").read_text(encoding="utf-8"))
    if mutation == "manifest_version":
        manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
        manifest["format_version"] = 2
        manifest_bytes = portfolio_demo.canonical_bytes(manifest)
        checksums = (bundle / "checksums.sha256").read_text(encoding="utf-8")
        checksums = checksums.replace(
            next(
                line.split("  ")[0]
                for line in checksums.splitlines()
                if line.endswith("manifest.json")
            ),
            portfolio_demo.sha256_hex(manifest_bytes),
        )
        (bundle / "manifest.json").write_bytes(manifest_bytes)
        (bundle / "checksums.sha256").write_text(
            checksums, encoding="utf-8", newline="\n"
        )
    elif mutation == "manifest_unknown":
        manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
        manifest["unknown"] = True
        manifest_bytes = portfolio_demo.canonical_bytes(manifest)
        checksums = (bundle / "checksums.sha256").read_text(encoding="utf-8")
        checksums = checksums.replace(
            next(
                line.split("  ")[0]
                for line in checksums.splitlines()
                if line.endswith("manifest.json")
            ),
            portfolio_demo.sha256_hex(manifest_bytes),
        )
        (bundle / "manifest.json").write_bytes(manifest_bytes)
        (bundle / "checksums.sha256").write_text(
            checksums, encoding="utf-8", newline="\n"
        )
    else:
        if mutation == "missing_simulator":
            report["simulators"].pop("combat")
        elif mutation == "missing_compatibility":
            report["compatibility"].pop("telemetry")
        else:
            report["simulators"] = []
        _rewrite_self_consistent_bundle(bundle, report)

    with pytest.raises(
        verify_portfolio_evidence.EvidenceVerificationError, match=expected
    ):
        verify_portfolio_evidence.verify_bundle(bundle)


def test_custom_nonempty_output_is_not_deleted(tmp_path: Path) -> None:
    output = tmp_path / "custom-output"
    output.mkdir()
    sentinel = output / "keep.txt"
    sentinel.write_text("do not delete\n", encoding="utf-8")

    with pytest.raises(ValueError, match="empty custom output"):
        portfolio_demo.generate_bundle(output)

    assert sentinel.read_text(encoding="utf-8") == "do not delete\n"


def test_evidence_records_executed_boundary_coverage(tmp_path: Path) -> None:
    report = json.loads(
        (
            portfolio_demo.generate_bundle(tmp_path / "evidence") / "report.json"
        ).read_text(encoding="utf-8")
    )

    assert report["compatibility"]["api"] == {
        "combat_response_status": 200,
        "config_import_status": 200,
        "external_service_error": {"error": "EXTERNAL_SERVICE_ERROR", "status": 502},
        "monte_carlo_iterations": 32,
        "monte_carlo_response_keys": [
            "avg_rounds",
            "draws",
            "f1_wins",
            "f2_wins",
            "iterations",
            "seed",
            "win_rate_f1",
        ],
        "monte_carlo_response_status": 200,
        "preset_list_status": 200,
        "preset_lookup_status": 200,
        "runs_status": 200,
        "telemetry_disabled": True,
        "validation_error_status": 422,
    }
    assert report["compatibility"]["celery"]["eager_task_invoked"] is True
    assert report["compatibility"]["frontend_fixtures"] == {
        "fixture_schema_assertion": "passed",
        "required_exports": [
            "createRng",
            "mockCombat",
            "mockLoot",
            "mockMonteCarlo",
            "MOCK_PRESETS",
            "MOCK_RUNS",
        ],
        "runtime": "static-contract-validated",
    }


def test_generator_fails_when_monte_carlo_api_boundary_fails(tmp_path: Path) -> None:
    from src import main
    from src.errors import ExternalServiceError

    celery_result = {
        "always_eager": True,
        "app_name": "game-systems-sandbox",
        "dispatch_mode": "eager-delay",
        "eager_propagates": True,
        "eager_task_invoked": True,
        "result_iterations": 8,
    }
    with patch.object(portfolio_demo, "_celery_evidence", return_value=celery_result):
        with patch.object(
            main.bridge,
            "simulate_monte_carlo",
            side_effect=ExternalServiceError("forced Monte Carlo failure"),
        ):
            with pytest.raises(AssertionError, match="Monte Carlo API"):
                portfolio_demo.generate_bundle(tmp_path / "evidence")


@pytest.mark.parametrize(
    ("target", "value"),
    [
        (("normalization", "ids"), {}),
        (("compatibility", "api", "monte_carlo_response_status"), "200"),
        (("compatibility", "api", "monte_carlo_response_status"), 502),
        (("compatibility", "celery", "eager_task_invoked"), "true"),
        (("compatibility", "frontend_fixtures", "required_exports"), "wrong"),
    ],
)
def test_verifier_rejects_malformed_nested_evidence(
    tmp_path: Path, target: tuple[str, ...], value: object
) -> None:
    bundle = portfolio_demo.generate_bundle(tmp_path / "evidence")
    report = json.loads((bundle / "report.json").read_text(encoding="utf-8"))
    destination = report
    for key in target[:-1]:
        destination = destination[key]
    destination[target[-1]] = value
    _rewrite_self_consistent_bundle(bundle, report)

    with pytest.raises(
        verify_portfolio_evidence.EvidenceVerificationError, match="semantic report"
    ):
        verify_portfolio_evidence.verify_bundle(bundle)


def test_verifier_rejects_false_frontend_runtime_claim(tmp_path: Path) -> None:
    bundle = portfolio_demo.generate_bundle(tmp_path / "evidence")
    report = json.loads((bundle / "report.json").read_text(encoding="utf-8"))
    report["compatibility"]["frontend_fixtures"]["runtime"] = (
        "frontend-runtime-executed"
    )
    report_without_hash = dict(report)
    report_without_hash.pop("reproducibility_hash")
    report["reproducibility_hash"] = portfolio_demo.sha256_hex(
        portfolio_demo.canonical_bytes(report_without_hash)
    )
    _rewrite_self_consistent_bundle(
        bundle, report, portfolio_demo._markdown_report(report).encode("utf-8")
    )

    with pytest.raises(
        verify_portfolio_evidence.EvidenceVerificationError,
        match="semantic report compatibility frontend_fixtures",
    ):
        verify_portfolio_evidence.verify_bundle(bundle)


def test_frontend_contract_fixture_rejects_malformed_json(
    tmp_path: Path, monkeypatch
) -> None:
    malformed = tmp_path / "frontend-contract.json"
    malformed.write_text("{not-json}\n", encoding="utf-8")
    monkeypatch.setattr(portfolio_demo, "FRONTEND_CONTRACT_FIXTURE", malformed)

    with pytest.raises(AssertionError, match="Frontend fixture contract"):
        portfolio_demo._frontend_fixture_evidence()
