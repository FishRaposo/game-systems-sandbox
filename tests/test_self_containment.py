"""Packaging contracts for the self-contained simulator distribution."""

from __future__ import annotations

import importlib
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

tomllib = importlib.import_module("tomllib" if sys.version_info >= (3, 11) else "tomli")


REPO_ROOT = Path(__file__).resolve().parents[1]
PROVENANCE_FILES = {"THIRD_PARTY_NOTICES.md"}
SCANNER_FIXTURE_FILES = {
    "tests/test_release_contracts.py",
    "tests/test_self_containment.py",
}
# Markers remove only deliberate regression literals; the rest of this file is scanned.
SCANNER_FIXTURE_MARKER = "scanner-fixture"
VENDOR_PACKAGE = "src/internal/vendor_core"
VENDORED_MODULES = {
    "__init__.py",
    "config.py",
    "database.py",
    "errors.py",
    "health.py",
    "logging.py",
    "redis.py",
    "tasks.py",
    "clients.py",
    "docparse.py",
}
ACTIONABLE_FILES = [
    ".github/workflows/ci.yml",
    "AGENTS.md",
    "Makefile",
    "README.md",
    "alembic/env.py",
    "docs/EXECUTION_PLAN.md",
    "docs/architecture.md",
    "docs/design-decisions.md",
    "docs/failure-modes.md",
    "docs/implementation_plan.md",
    "docs/roadmap.md",
    "docs/security.md",
]


def test_vendored_runtime_modules_import_without_former_package() -> None:
    """The server import closure is owned by this distribution."""
    from src.internal.vendor_core import (
        config,
        database,
        docparse,
        errors,
        health,
        logging,
        redis,
        tasks,
    )

    assert config.BaseAppConfig is not None
    assert database.DatabaseManager is not None
    assert docparse is not None
    assert errors.ExternalServiceError is not None
    assert health.check_health is not None
    assert logging.setup_logging is not None
    assert redis.RedisManager is not None
    assert tasks.create_celery_app is not None


def test_project_modules_import_without_shared_core() -> None:
    """Settings, DB, API, worker, bridge, and legacy errors use the private core."""
    from src import bridge, db, errors, main, worker
    from src.config import AppConfig

    assert AppConfig().APP_NAME == "game-systems-sandbox"
    assert db.DatabaseManager is not None
    assert errors.ExternalServiceError is not None
    assert main.app.title == "game-systems-sandbox"
    assert worker.celery_app.main == "game-systems-sandbox"
    assert bridge.RUNNERS["combat"] == "combat_runner.ts"


def test_optional_worker_dependencies_do_not_block_default_imports() -> None:
    """Redis and Celery remain optional for the offline simulator/API install."""
    script = """
import importlib.abc
import sys

class BlockOptionalImports(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.', 1)[0] in {'celery', 'psycopg', 'redis'}:
            raise ImportError(f'blocked optional dependency: {fullname}')
        return None

sys.meta_path.insert(0, BlockOptionalImports())
from src.internal.vendor_core.redis import RedisManager
from src.internal.vendor_core.tasks import create_celery_app
from src.main import app

assert RedisManager('redis://localhost:6379/0').ping() is False
assert app.title == 'game-systems-sandbox'
app = create_celery_app('offline-sandbox')
assert app.main == 'offline-sandbox'

@app.task(name='offline-task')
def task() -> str:
    return 'ok'

assert app.tasks['offline-task']() == 'ok'
"""
    result = subprocess.run(
        [sys.executable, "-c", script],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_wheel_includes_internal_namespace(tmp_path: Path) -> None:
    """The built distribution contains every runtime vendor module."""
    wheel_dir = tmp_path / "wheel"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "wheel",
            "--no-deps",
            "--no-cache-dir",
            "--no-build-isolation",
            "--wheel-dir",
            str(wheel_dir),
            ".",
        ],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    wheel = next(wheel_dir.glob("game_systems_sandbox-*.whl"))
    with zipfile.ZipFile(wheel) as archive:
        contents = set(archive.namelist())
    assert {f"{VENDOR_PACKAGE}/{module}" for module in VENDORED_MODULES} <= contents


def test_installed_wheel_imports_required_surfaces_without_external_core(
    tmp_path: Path,
) -> None:
    """An installed wheel imports its API surface while refusing the retired package."""
    wheel_dir = tmp_path / "wheel"
    venv_dir = tmp_path / "venv"
    subprocess.run(
        [sys.executable, "-m", "venv", "--system-site-packages", str(venv_dir)],
        check=True,
    )
    venv_python = venv_dir / (
        "Scripts/python.exe" if sys.platform == "win32" else "bin/python"
    )
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "wheel",
            "--no-deps",
            "--no-cache-dir",
            "--no-build-isolation",
            "-w",
            str(wheel_dir),
            ".",
        ],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    wheel = next(wheel_dir.glob("game_systems_sandbox-*.whl"))
    subprocess.run(
        [
            str(venv_python),
            "-m",
            "pip",
            "install",
            "--no-deps",
            str(wheel),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    script = """
import importlib.abc
import sys
class BlockRetiredCore(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.', 1)[0] == 'shared_core':  # scanner-fixture
            raise ImportError('retired external core blocked')
        return None
sys.meta_path.insert(0, BlockRetiredCore())
from src import bridge, db, errors, main
from src.config import AppConfig
from src.internal.vendor_core import (
    clients, config, database, docparse, errors as vendor_errors, health, logging,
    redis, tasks,
)
assert AppConfig().APP_NAME == 'game-systems-sandbox'
assert bridge.RUNNERS['combat'] == 'combat_runner.ts'
assert db.RunHistory is not None
assert errors.ExternalServiceError is vendor_errors.ExternalServiceError
assert main.app.title == 'game-systems-sandbox'
assert all((clients, config, database, docparse, health, logging, redis, tasks))
"""
    result = subprocess.run(
        [str(venv_python), "-c", script],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_install_and_operational_references_are_self_contained() -> None:
    """Active instructions neither install nor import the former shared package."""
    project = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text("utf-8"))
    assert all(
        "shared-core" not in dependency  # scanner-fixture
        for dependency in project["project"]["dependencies"]
    )
    assert "psycopg[binary]>=3.1.0" not in project["project"]["dependencies"]
    assert "celery>=5.3.0" not in project["project"]["dependencies"]
    assert "redis>=5.0.0" not in project["project"]["dependencies"]
    for relative_path in ACTIONABLE_FILES:
        contents = (REPO_ROOT / relative_path).read_text("utf-8")
        assert "shared_core" not in contents  # scanner-fixture
        assert "shared-core" not in contents  # scanner-fixture
        assert "operator-shared-core" not in contents  # scanner-fixture
        assert "../shared-core" not in contents  # scanner-fixture


def test_tracked_runtime_and_docs_have_no_external_install_or_import_reference() -> (
    None
):
    """Only provenance and explicit contract assertions may name the retired core."""
    tracked = subprocess.run(
        ["git", "ls-files"], cwd=REPO_ROOT, check=True, capture_output=True, text=True
    ).stdout.splitlines()
    for relative in tracked:
        path = REPO_ROOT / relative
        if relative in PROVENANCE_FILES or not _is_operational_text(path):
            continue
        contents = _without_explicit_test_fixtures(relative, path.read_text("utf-8"))
        assert not _forbidden_references(contents), relative


def _is_operational_text(path: Path) -> bool:
    """Treat every tracked UTF-8, non-binary file as operationally scannable."""
    try:
        contents = path.read_text("utf-8")
    except UnicodeDecodeError:
        return False
    return "\0" not in contents


def _without_explicit_test_fixtures(relative: str, contents: str) -> str:
    """Remove only marked literals that prove the scanner rejects forbidden forms."""
    if relative not in SCANNER_FIXTURE_FILES:
        return contents
    return "\n".join(
        line for line in contents.splitlines() if SCANNER_FIXTURE_MARKER not in line
    )


def _forbidden_references(contents: str) -> list[str]:
    contents = re.sub(r"\\(?:\r\n?|\n)", " ", contents)
    former_module = "shared" + "_core"
    former_distribution = "shared" + "-core"
    retired_distribution = "operator-" + former_distribution
    forms = {
        "external import": re.compile(
            rf"\b(?:from|import)[ \t]+{re.escape(former_module)}\b"
        ),
        "retired package": re.compile(
            rf"\b(?:{re.escape(former_distribution)}|"
            rf"{re.escape(retired_distribution)})\b"
        ),
        "Git install": re.compile(r"git\+[a-z][a-z0-9+.-]*://"),
        "sibling install": re.compile(r"\.\.[\\/](?:operator[-_])?shared[-_]core\b"),
    }
    return [label for label, pattern in forms.items() if pattern.search(contents)]


def test_forbidden_reference_scanner_catches_every_declaration_form() -> None:
    fixtures = {
        "external import": "from shared_core import x",  # scanner-fixture
        "retired package": "operator-shared-core",  # scanner-fixture
        "Git install": "pip install git+https://x",  # scanner-fixture
        "sibling install": "pip install -e ../shared-core",  # scanner-fixture
        "Git SSH declaration": "shared_core @ git+ssh://x",  # scanner-fixture
        "sibling short editable": "-e ../shared_core",  # scanner-fixture
        "sibling long editable": "--editable ../shared_core",  # scanner-fixture
    }
    for expected, contents in fixtures.items():
        category = (
            expected
            if expected
            in {"external import", "retired package", "Git install", "sibling install"}
            else ("Git install" if "Git" in expected else "sibling install")
        )
        assert category in _forbidden_references(contents)


@pytest.mark.parametrize(
    ("contents", "category"),
    [
        ('-e "../shared_core"', "sibling install"),  # scanner-fixture
        ('--editable "../shared_core"', "sibling install"),  # scanner-fixture
        (r"pip install -e ..\shared_core", "sibling install"),  # scanner-fixture
        ("shared_core @ git+file:///x", "Git install"),  # scanner-fixture
        ("import\tshared_core", "external import"),  # scanner-fixture
    ],
)
def test_forbidden_reference_scanner_rejects_actionable_variants(
    contents: str, category: str
) -> None:
    assert category in _forbidden_references(contents)


@pytest.mark.parametrize(
    "contents",
    [
        "from " + "\\" + "\n" + "shared_core import Error",  # scanner-fixture
        "import" + "\\" + "\n" + "shared_core",  # scanner-fixture
    ],
)
def test_forbidden_reference_scanner_rejects_python_line_continuation_imports(
    contents: str,
) -> None:
    assert "external import" in _forbidden_references(contents)


@pytest.mark.parametrize(
    "relative",
    ["alembic/README", ".gitignore", "frontend/.dockerignore", "frontend/.gitignore"],
)
def test_operational_text_scanner_includes_extensionless_and_ignore_files(
    relative: str,
) -> None:
    assert _is_operational_text(REPO_ROOT / relative)


def test_license_and_provenance_notice_record_the_vendored_source() -> None:
    license_text = (REPO_ROOT / "LICENSE").read_text("utf-8")
    notice = (REPO_ROOT / "THIRD_PARTY_NOTICES.md").read_text("utf-8")

    assert "Copyright (c) 2026 Vinícius Raposo" in license_text
    assert "dbf276a7708da65b55e1f10b35af634b300d1f07" in notice
    assert "src.internal.vendor_core" in notice
