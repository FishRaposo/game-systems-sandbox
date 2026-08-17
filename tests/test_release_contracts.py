"""Executable release contracts for installs, scans, frontend, and Docker."""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

import pytest

from scripts import check_release_contracts

tomllib = importlib.import_module("tomllib" if sys.version_info >= (3, 11) else "tomli")

ROOT = Path(__file__).resolve().parents[1]


def test_release_scanner_rejects_secrets_and_external_install_paths(
    tmp_path: Path,
) -> None:
    secret = tmp_path / "secret.env"
    secret.write_text("AWS_ACCESS_KEY_ID=AKIAABCDEFGHIJKLMNOP\n", encoding="utf-8")
    forbidden = tmp_path / "requirements.txt"
    forbidden.write_text(
        "retired-core @ git+https://example.invalid/core.git\n",  # scanner-fixture
        encoding="utf-8",
    )

    findings = check_release_contracts.scan_files([secret, forbidden])

    assert any("credential" in finding for finding in findings)
    assert any("Git dependency" in finding for finding in findings)


@pytest.mark.parametrize(
    "declaration",
    [
        "dependency @ git+https://example.invalid/repo.git",  # scanner-fixture
        "dependency @ git+ssh://git@example.invalid/repo.git",  # scanner-fixture
        "git://example.invalid/repo.git",  # scanner-fixture
        "git@example.invalid:owner/repo.git",  # scanner-fixture
        "https://example.invalid/owner/repo.git",  # scanner-fixture
        "-e ../sibling-package",  # scanner-fixture
    ],
)
def test_release_scanner_rejects_all_external_dependency_declarations(
    tmp_path: Path, declaration: str
) -> None:
    source = tmp_path / "release-input.txt"
    source.write_text(declaration, encoding="utf-8")

    assert check_release_contracts.scan_files([source])


def test_release_scanner_excludes_only_explicit_fixture_and_provenance_paths() -> None:
    assert check_release_contracts.is_excluded(Path("tests/fixture.txt"))
    assert check_release_contracts.is_excluded(Path("THIRD_PARTY_NOTICES.md"))
    assert not check_release_contracts.is_excluded(Path("docs/release.md"))


def test_release_contract_scripts_scan_the_tracked_operational_surfaces() -> None:
    assert set(check_release_contracts.OPERATIONAL_PATHS) >= {
        ".github/workflows/ci.yml",
        "Makefile",
        "docker-compose.yml",
        "frontend/Dockerfile",
    }


def test_lockfile_installs_and_ci_gates_are_declared() -> None:
    root_package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    frontend_package = json.loads(
        (ROOT / "frontend" / "package.json").read_text(encoding="utf-8")
    )
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")

    assert root_package["scripts"]["ci"] == "npm ci"
    assert frontend_package["scripts"]["lint"] == "eslint ."
    assert "eslint" in frontend_package["devDependencies"]
    assert "npm ci" in makefile
    assert "cd frontend && npm ci" in makefile
    assert "verify-browser: frontend-e2e" in makefile
    assert "frontend-e2e:" in makefile
    assert "frontend-e2e" not in makefile.split("verify:", 1)[1].splitlines()[0]
    for required_gate in (
        "ruff format --check",
        "pyright",
        "pip wheel",
        "alembic upgrade head",
        "alembic upgrade head --sql",
        "check_release_contracts.py",
        "verify_portfolio_evidence.py",
        "npm ci",
        "frontend",
        "playwright",
    ):
        assert required_gate in workflow


def test_canonical_dev_extra_includes_alembic_without_postgres_driver() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")

    dev_dependencies = project["project"]["optional-dependencies"]["dev"]
    postgres_dependencies = project["project"]["optional-dependencies"]["postgres"]
    assert any(dependency.startswith("alembic>=") for dependency in dev_dependencies)
    assert not any(
        dependency.startswith("psycopg[binary]>=") for dependency in dev_dependencies
    )
    assert any(
        dependency.startswith("psycopg[binary]>=")
        for dependency in postgres_dependencies
    )
    assert "-e .[dev]" in requirements


def test_docker_runtime_and_generated_outputs_are_release_safe() -> None:
    dockerfile = (ROOT / "frontend" / "Dockerfile").read_text(encoding="utf-8")
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    root_ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    frontend_ignore = (ROOT / "frontend" / ".gitignore").read_text(encoding="utf-8")

    assert "npm ci --omit=dev" in dockerfile
    assert 'profiles: ["integration"]' in compose
    assert "playwright-report" in frontend_ignore
    assert "test-results" in frontend_ignore
    assert ".next" in frontend_ignore
    assert "playwright-report" in root_ignore


def test_playwright_uses_an_isolated_dashboard_port() -> None:
    config = (ROOT / "frontend" / "playwright.config.ts").read_text(encoding="utf-8")

    assert 'baseURL: "http://127.0.0.1:3100"' in config
    assert 'command: "npm run dev -- --hostname 127.0.0.1 --port 3100"' in config


def test_public_setup_and_provenance_copy_match_the_release_contracts() -> None:
    root_package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    architecture = (ROOT / "docs" / "architecture.md").read_text(encoding="utf-8")
    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")

    assert root_package["engines"]["node"] == ">=20 <21"
    assert "Node.js >=20 <21" in readme
    assert "Node.js 18+" not in readme
    assert "offline in-memory task registry" in readme
    assert "offline in-memory task registry" in architecture
    assert "docparse.py" in notices
    assert "beyond the proven runtime import set" in " ".join(notices.split())
