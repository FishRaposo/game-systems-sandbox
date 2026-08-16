"""Python <-> TypeScript simulator bridge.

The simulation math lives in TypeScript (``src/simulators/*.ts``); this module
invokes the matching ``*_runner.ts`` entry point in a subprocess, passing the
request as a single JSON argument and parsing the JSON the runner prints to
stdout.

Why a subprocess instead of a port of the logic? It keeps a *single source of
truth* for the game math (the TS modules are also unit-tested with vitest and
runnable in a browser) and demonstrates a realistic polyglot bridge. The cost is
process-spawn latency per call, which is acceptable for a sandbox/demo and is
documented as a known limitation.

The runner command is configurable (``TSX_COMMAND``) so tests can mock or swap it,
and every simulator is reachable through the generic :func:`run_simulator`
dispatch so the FastAPI layer stays thin.
"""

from __future__ import annotations

import json
import shlex
import shutil
import subprocess
from pathlib import Path
from typing import Any

from loguru import logger

from src.errors import ExternalServiceError, ValidationError

SRC_DIR = Path(__file__).resolve().parent
SIMULATORS_DIR = SRC_DIR / "simulators"
PROJECT_ROOT = SRC_DIR.parent


# Prefer the project-local `tsx` binary (in node_modules/.bin) when present — it
# is ~3x faster than `npx tsx`, which re-resolves the package on every call.
def _default_tsx_command() -> str:
    for name in ("tsx.cmd", "tsx"):
        candidate = PROJECT_ROOT / "node_modules" / ".bin" / name
        if candidate.exists():
            return str(candidate)
    return "npx tsx"


DEFAULT_TSX_COMMAND = _default_tsx_command()

# Logical simulator name -> runner script.
RUNNERS: dict[str, str] = {
    "combat": "combat_runner.ts",
    "monte-carlo": "monte_carlo_runner.ts",
    "loot": "loot_runner.ts",
    "xp": "xp_runner.ts",
    "economy": "economy_runner.ts",
    "balance": "balance_runner.ts",
}


def _resolve_command(tsx_command: str) -> list[str]:
    """Split the configured TSX command (e.g. 'npx tsx') into argv tokens.

    On Windows the launcher (``npx``) is really ``npx.cmd``; ``subprocess`` won't
    auto-resolve the extension without ``shell=True``, so we resolve the first
    token through ``shutil.which`` to its concrete path. Falls back to the raw
    token if resolution fails (so a mocked/aliased command still works).
    """
    # shlex with posix=False keeps Windows paths intact.
    tokens = shlex.split(tsx_command, posix=False)
    if not tokens:
        return tokens
    resolved = shutil.which(tokens[0])
    if resolved:
        tokens[0] = resolved
    return tokens


def run_ts_script(
    script_name: str,
    args: dict[str, Any],
    tsx_command: str | None = None,
    timeout: int = 30,
) -> dict[str, Any]:
    """Execute a single TypeScript runner and return its parsed JSON output.

    Raises :class:`ExternalServiceError` if the subprocess fails, times out, or
    emits something that isn't JSON — so the API can map it to a 502.
    """
    tsx_command = tsx_command or DEFAULT_TSX_COMMAND
    ts_path = SIMULATORS_DIR / script_name
    if not ts_path.exists():
        raise ExternalServiceError(f"Simulator runner not found: {script_name}")

    cmd = [*_resolve_command(tsx_command), str(ts_path), json.dumps(args)]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(PROJECT_ROOT),
        )
    except FileNotFoundError as exc:
        raise ExternalServiceError(
            f"TypeScript runtime not available (command: {tsx_command!r}): {exc}"
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise ExternalServiceError(
            f"Simulator '{script_name}' timed out after {timeout}s"
        ) from exc

    if result.returncode != 0:
        stderr = result.stderr.strip() or "TypeScript execution failed"
        logger.error(f"Simulator '{script_name}' failed: {stderr}")
        raise ExternalServiceError(f"Simulator '{script_name}' failed: {stderr}")

    stdout = result.stdout.strip()
    # Runners print a single JSON line last; take the final non-empty line so
    # stray console noise (e.g. tsx warnings) doesn't break parsing.
    last_line = ""
    for line in stdout.splitlines():
        if line.strip():
            last_line = line.strip()
    try:
        payload = json.loads(last_line)
    except json.JSONDecodeError as exc:
        raise ExternalServiceError(
            f"Simulator '{script_name}' returned non-JSON output: {stdout[:300]}"
        ) from exc
    if not isinstance(payload, dict):
        raise ExternalServiceError(
            f"Simulator '{script_name}' returned a JSON object expected response"
        )
    return payload


def run_simulator(
    kind: str,
    args: dict[str, Any],
    tsx_command: str | None = None,
    timeout: int = 30,
) -> dict[str, Any]:
    """Generic dispatch: run the simulator named ``kind`` with ``args``."""
    runner = RUNNERS.get(kind)
    if runner is None:
        raise ValidationError(f"Unknown simulator '{kind}'. Valid: {sorted(RUNNERS)}")
    return run_ts_script(runner, args, tsx_command=tsx_command, timeout=timeout)


# --- Typed convenience wrappers (used by the API + demo) -------------------


def simulate_combat(
    attacker: dict, defender: dict, seed: int | None = None, **kw: Any
) -> dict:
    return run_simulator(
        "combat", {"attacker": attacker, "defender": defender, "seed": seed}, **kw
    )


def simulate_monte_carlo(
    f1: dict, f2: dict, iterations: int, seed: int | None = None, **kw: Any
) -> dict:
    return run_simulator(
        "monte-carlo",
        {"f1": f1, "f2": f2, "iterations": iterations, "seed": seed},
        **kw,
    )


def roll_loot_table(
    table: list[dict], rolls: int = 1, seed: int | None = None, **kw: Any
) -> dict:
    return run_simulator("loot", {"table": table, "rolls": rolls, "seed": seed}, **kw)


def calculate_xp(
    level: float,
    base: float | None = None,
    exponent: float | None = None,
    max_level: int | None = None,
    **kw: Any,
) -> dict:
    payload: dict[str, Any] = {"level": level}
    if base is not None:
        payload["base"] = base
    if exponent is not None:
        payload["exponent"] = exponent
    if max_level is not None:
        payload["maxLevel"] = max_level
    return run_simulator("xp", payload, **kw)


def simulate_economy(
    config: dict, rounds: int = 50, seed: int | None = None, **kw: Any
) -> dict:
    return run_simulator(
        "economy", {"config": config, "rounds": rounds, "seed": seed}, **kw
    )


def compare_balance(
    a: dict, b: dict, iterations: int = 1000, seed: int | None = None, **kw: Any
) -> dict:
    return run_simulator(
        "balance", {"a": a, "b": b, "iterations": iterations, "seed": seed}, **kw
    )
