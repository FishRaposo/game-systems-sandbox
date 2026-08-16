"""Preset library and config import/export.

Presets are JSON documents under ``configs/`` describing a ready-to-run
simulation (a ``kind`` such as ``combat``/``loot``/``xp``/``economy``/``balance``
plus its ``params``). The API can list them, fetch one, and save new ones, so a
dashboard can offer a "load preset" dropdown and let users share configs.

Import/export are intentionally thin: a config *is* JSON, so export is a
normalized dump and import is a validated parse. Validation keeps obviously bad
documents (missing ``kind`` or ``params``) out of the simulators.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

from src.errors import NotFoundError, ValidationError

VALID_KINDS = {"combat", "monte-carlo", "loot", "xp", "economy", "balance"}

_NAME_RE = re.compile(r"^[a-zA-Z0-9_-]+$")
_NO_DROP_KEY = "__none__"


def _require_finite_json(value: Any) -> None:
    """Reject non-finite numbers recursively before JSON reaches a runner."""
    if isinstance(value, float) and not math.isfinite(value):
        raise ValidationError("Config values must be finite JSON numbers")
    if isinstance(value, dict):
        for nested in value.values():
            _require_finite_json(nested)
    elif isinstance(value, list):
        for nested in value:
            _require_finite_json(nested)


def _validate_loot_params(params: dict[str, Any]) -> None:
    """Guard runner-owned loot constraints that would otherwise fail as a 502."""
    table = params.get("table")
    if not isinstance(table, list) or not table:
        raise ValidationError("Loot config 'table' must be a non-empty array")
    total_chance = 0.0
    for item in table:
        if not isinstance(item, dict):
            raise ValidationError("Each loot item must be an object")
        if item.get("id") == _NO_DROP_KEY:
            raise ValidationError(f'Loot item id "{_NO_DROP_KEY}" is reserved')
        chance = item.get("chance")
        if not isinstance(chance, (int, float)) or isinstance(chance, bool):
            raise ValidationError("Loot item chance must be a number")
        if not 0.0 <= chance <= 1.0:
            raise ValidationError("Loot item chance must be between 0 and 1")
        total_chance += float(chance)
    if total_chance > 1.0 + 1e-12:
        raise ValidationError("Loot item chances must sum to at most 1")
    _validate_bounded_integer(
        params.get("rolls", 1), "Loot config 'rolls'", 1, 1_000_000
    )


def _validate_bounded_integer(
    value: Any, label: str, minimum: int, maximum: int
) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValidationError(f"{label} must be an integer")
    if not minimum <= value <= maximum:
        raise ValidationError(f"{label} must be between {minimum} and {maximum}")


def _validate_positive_number(value: Any, label: str) -> None:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValidationError(f"{label} must be a number")
    if not float(value) > 0:
        raise ValidationError(f"{label} must be greater than zero")


def _validate_non_negative_number(value: Any, label: str) -> None:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValidationError(f"{label} must be a number")
    if value < 0:
        raise ValidationError(f"{label} must be non-negative")


def _validate_probability(value: Any, label: str) -> None:
    _validate_non_negative_number(value, label)
    if value > 1.0:
        raise ValidationError(f"{label} must be between 0 and 1")


def _validate_object(value: Any, label: str) -> None:
    if not isinstance(value, dict):
        raise ValidationError(f"{label} must be an object")


def _validate_objects(params: dict[str, Any], *names: str) -> None:
    for name in names:
        _validate_object(params.get(name), name)


def _validate_combat_params(params: dict[str, Any]) -> None:
    if {"attacker", "defender"} <= params.keys():
        _validate_objects(params, "attacker", "defender")
    else:
        _validate_objects(params, "f1", "f2")


def _validate_monte_carlo_params(params: dict[str, Any]) -> None:
    _validate_objects(params, "f1", "f2")
    _validate_bounded_integer(
        params.get("iterations", 1000), "Monte Carlo iterations", 1, 100_000
    )


def _validate_xp_params(params: dict[str, Any]) -> None:
    _validate_positive_number(params.get("level"), "XP level")
    for key in ("base", "exponent"):
        if key in params:
            _validate_positive_number(params[key], f"XP {key}")
    if "maxLevel" in params:
        _validate_bounded_integer(params["maxLevel"], "XP maxLevel", 1, 1000)


def _validate_economy_params(params: dict[str, Any]) -> None:
    economy = params.get("config")
    if not isinstance(economy, dict):
        raise ValidationError("Economy config requires a config object")
    _validate_positive_number(economy.get("players"), "Economy config players")
    for key in ("startingGold", "goldPerRound", "flatSinkPerRound"):
        _validate_non_negative_number(economy.get(key), f"Economy config {key}")
    _validate_probability(economy.get("taxRate"), "Economy config taxRate")
    if "volatility" in economy:
        _validate_probability(economy["volatility"], "Economy config volatility")
    if "goodsSupply" in economy:
        _validate_positive_number(economy["goodsSupply"], "Economy config goodsSupply")
    _validate_bounded_integer(params.get("rounds", 50), "Economy rounds", 1, 10_000)


def _validate_balance_params(params: dict[str, Any]) -> None:
    for side_name in ("a", "b"):
        side = params.get(side_name)
        if not isinstance(side, dict):
            raise ValidationError(f"Balance {side_name} must be an object")
        _validate_objects(side, "f1", "f2")
    _validate_bounded_integer(
        params.get("iterations", 1000), "Balance iterations", 1, 100_000
    )


_KIND_VALIDATORS = {
    "combat": _validate_combat_params,
    "monte-carlo": _validate_monte_carlo_params,
    "loot": _validate_loot_params,
    "xp": _validate_xp_params,
    "economy": _validate_economy_params,
    "balance": _validate_balance_params,
}


def _validate_kind_params(kind: str, params: dict[str, Any]) -> None:
    if "seed" in params:
        _validate_bounded_integer(params["seed"], "Config 'seed'", -(2**63), 2**63 - 1)
    _KIND_VALIDATORS[kind](params)


class PresetStore:
    """File-backed store of JSON simulation presets."""

    def __init__(self, presets_dir: str | Path = "configs") -> None:
        self.dir = Path(presets_dir)
        self.dir.mkdir(parents=True, exist_ok=True)

    # --- listing / loading -------------------------------------------------
    def list_presets(self) -> list[dict[str, Any]]:
        """Return preset summaries (name, kind, description) sorted by name."""
        summaries: list[dict[str, Any]] = []
        for path in sorted(self.dir.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                continue
            summaries.append(
                {
                    "name": data.get("name", path.stem),
                    "kind": data.get("kind", "unknown"),
                    "description": data.get("description", ""),
                }
            )
        return summaries

    def get_preset(self, name: str) -> dict[str, Any]:
        """Load a single preset by name. Raises NotFoundError if missing."""
        path = self._path_for(name)
        if not path.exists():
            raise NotFoundError(f"Preset '{name}' not found")
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            raise ValidationError(f"Preset '{name}' is not valid JSON: {exc}") from exc

    # --- saving ------------------------------------------------------------
    def save_preset(self, preset: dict[str, Any]) -> dict[str, Any]:
        """Validate and persist a preset, returning the stored document."""
        normalized = validate_config(preset)
        path = self._path_for(normalized["name"])
        path.write_text(
            json.dumps(normalized, indent=2, sort_keys=False) + "\n",
            encoding="utf-8",
        )
        return normalized

    def _path_for(self, name: str) -> Path:
        if not name or not _NAME_RE.match(name):
            raise ValidationError(
                "Preset name must be non-empty and contain only letters, "
                "digits, hyphens, or underscores"
            )
        return self.dir / f"{name}.json"


def validate_config(config: dict[str, Any]) -> dict[str, Any]:
    """Validate a preset/config document and return a normalized copy.

    A valid document has a ``name``, a ``kind`` in :data:`VALID_KINDS`, and a
    ``params`` object. ``description`` is optional. Raises
    :class:`src.internal.vendor_core.errors.ValidationError` on any problem.
    """
    if not isinstance(config, dict):
        raise ValidationError("Config must be a JSON object")

    name = config.get("name")
    if not isinstance(name, str) or not name.strip():
        raise ValidationError(
            "Config 'name' is required and must be a non-empty string"
        )
    if not _NAME_RE.match(name):
        raise ValidationError(
            "Config 'name' may only contain letters, digits, hyphens, underscores"
        )

    kind = config.get("kind")
    if kind not in VALID_KINDS:
        raise ValidationError(
            f"Config 'kind' must be one of {sorted(VALID_KINDS)}, got {kind!r}"
        )

    params = config.get("params")
    if not isinstance(params, dict):
        raise ValidationError("Config 'params' is required and must be an object")
    _require_finite_json(params)
    _validate_kind_params(kind, params)

    description = config.get("description", "")
    if not isinstance(description, str):
        raise ValidationError("Config 'description' must be a string")

    return {
        "name": name,
        "kind": kind,
        "description": description,
        "params": params,
    }


def export_config(config: dict[str, Any]) -> str:
    """Serialize a (validated) config to a pretty JSON string for download."""
    normalized = validate_config(config)
    return json.dumps(normalized, indent=2, sort_keys=False)


def import_config(raw: str | dict[str, Any]) -> dict[str, Any]:
    """Parse and validate a config from a JSON string or dict."""
    if isinstance(raw, str):
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValidationError(f"Invalid JSON: {exc}") from exc
    else:
        data = raw
    return validate_config(data)
