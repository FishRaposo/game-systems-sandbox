"""Contract tests for the deterministic portfolio evidence bundle."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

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
