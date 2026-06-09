import json
import subprocess
import sys
from pathlib import Path
from typing import Any

SRC_DIR = Path(__file__).resolve().parent
SIMULATORS_DIR = SRC_DIR / "simulators"


def _run_ts_script(script_name: str, args: dict[str, Any]) -> dict:
    ts_path = SIMULATORS_DIR / script_name
    input_json = json.dumps(args)
    result = subprocess.run(
        ["npx", "tsx", str(ts_path), input_json],
        capture_output=True,
        text=True,
        timeout=30,
        cwd=str(SRC_DIR.parent),
    )
    if result.returncode != 0:
        return {"error": result.stderr.strip() or "TypeScript execution failed"}
    try:
        return json.loads(result.stdout.strip())
    except json.JSONDecodeError:
        return {"error": "Invalid JSON response", "raw": result.stdout[:500]}


def simulate_combat(attacker: dict, defender: dict) -> dict:
    return _run_ts_script(
        "combat_runner.ts",
        {"attacker": attacker, "defender": defender},
    )


def simulate_monte_carlo(f1: dict, f2: dict, iterations: int) -> dict:
    return _run_ts_script(
        "monte_carlo_runner.ts",
        {"f1": f1, "f2": f2, "iterations": iterations},
    )


def roll_loot_table(table: list[dict]) -> dict:
    return _run_ts_script(
        "loot_runner.ts",
        {"table": table},
    )


def calculate_xp(level: float) -> dict:
    return _run_ts_script("xp_runner.ts", {"level": level})
