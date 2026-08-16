"""Unit tests for the preset store and config import/export."""

from __future__ import annotations

import json
import math

import pytest

from src.internal.vendor_core.errors import NotFoundError, ValidationError
from src.presets import (
    PresetStore,
    export_config,
    import_config,
    validate_config,
)

VALID = {"name": "demo", "kind": "xp", "params": {"level": 5}}


def test_validate_config_accepts_valid():
    out = validate_config(VALID)
    assert out["name"] == "demo"
    assert out["kind"] == "xp"
    assert out["description"] == ""


@pytest.mark.parametrize(
    "bad",
    [
        {"kind": "xp", "params": {}},  # no name
        {"name": "x", "params": {}},  # no kind
        {"name": "x", "kind": "bogus", "params": {}},  # bad kind
        {"name": "x", "kind": "xp"},  # no params
        {"name": "bad name!", "kind": "xp", "params": {}},  # bad chars
        {"name": "", "kind": "xp", "params": {}},  # empty name
    ],
)
def test_validate_config_rejects(bad):
    with pytest.raises(ValidationError):
        validate_config(bad)


def test_export_then_import_roundtrip():
    exported = export_config(VALID)
    assert isinstance(exported, str)
    reimported = import_config(exported)
    assert reimported["name"] == "demo"


def test_import_config_rejects_bad_json():
    with pytest.raises(ValidationError):
        import_config("{not valid json")


def test_import_config_accepts_dict():
    assert import_config(VALID)["kind"] == "xp"


@pytest.mark.parametrize(
    "preset",
    [
        {**VALID, "params": {"level": math.nan}},
        {
            "name": "reserved-loot",
            "kind": "loot",
            "params": {"table": [{"id": "__none__", "chance": 1.0}]},
        },
        {
            "name": "impossible-loot",
            "kind": "loot",
            "params": {
                "table": [
                    {"id": "first", "chance": 0.8},
                    {"id": "second", "chance": 0.3},
                ]
            },
        },
    ],
)
def test_import_config_rejects_non_finite_or_reserved_loot_data(preset):
    with pytest.raises(ValidationError):
        import_config(preset)


def test_import_config_rejects_non_string_description():
    with pytest.raises(ValidationError):
        import_config({**VALID, "description": {"not": "text"}})


@pytest.mark.parametrize(
    "preset",
    [
        {
            "name": "too-many-fights",
            "kind": "monte-carlo",
            "params": {"f1": {}, "f2": {}, "iterations": 100_001},
        },
        {
            "name": "too-many-rolls",
            "kind": "loot",
            "params": {"table": [{"id": "coin", "chance": 1.0}], "rolls": 1_000_001},
        },
        {"name": "empty-combat", "kind": "combat", "params": {}},
    ],
)
def test_import_config_rejects_missing_or_oversized_kind_specific_params(preset):
    with pytest.raises(ValidationError):
        import_config(preset)


@pytest.mark.parametrize(
    "preset",
    [
        {
            "name": "negative-fighter-hp",
            "kind": "monte-carlo",
            "params": {
                "f1": {"name": "A", "hp": -1, "attack": 1},
                "f2": {"name": "B", "hp": 10, "attack": 1},
                "iterations": 10,
            },
        },
        {
            "name": "loot-item-without-id",
            "kind": "loot",
            "params": {"table": [{"chance": 1.0}], "rolls": 1},
        },
        {
            "name": "balance-side-without-label",
            "kind": "balance",
            "params": {
                "a": {
                    "f1": {"name": "A", "hp": 10, "attack": 1},
                    "f2": {"name": "B", "hp": 10, "attack": 1},
                },
                "b": {
                    "f1": {"name": "A", "hp": 10, "attack": 1},
                    "f2": {"name": "B", "hp": 10, "attack": 1},
                },
                "iterations": 10,
            },
        },
    ],
)
def test_config_import_uses_the_simulator_request_schema(preset):
    with pytest.raises(ValidationError):
        import_config(preset)


def test_store_list_and_get(tmp_path):
    store = PresetStore(tmp_path)
    (tmp_path / "p1.json").write_text(
        json.dumps({"name": "p1", "kind": "loot", "description": "d", "params": {}})
    )
    listed = store.list_presets()
    assert listed == [{"name": "p1", "kind": "loot", "description": "d"}]
    assert store.get_preset("p1")["kind"] == "loot"


def test_store_get_missing_raises(tmp_path):
    store = PresetStore(tmp_path)
    with pytest.raises(NotFoundError):
        store.get_preset("ghost")


def test_store_save_and_reload(tmp_path):
    store = PresetStore(tmp_path)
    saved = store.save_preset(VALID)
    assert saved["name"] == "demo"
    assert (tmp_path / "demo.json").exists()
    assert store.get_preset("demo")["params"]["level"] == 5


def test_store_save_rejects_bad_name(tmp_path):
    store = PresetStore(tmp_path)
    with pytest.raises(ValidationError):
        store.save_preset({"name": "../escape", "kind": "xp", "params": {}})


def test_store_skips_corrupt_files_in_listing(tmp_path):
    store = PresetStore(tmp_path)
    (tmp_path / "good.json").write_text(
        json.dumps({"name": "good", "kind": "xp", "params": {}})
    )
    (tmp_path / "bad.json").write_text("{ corrupt")
    names = {p["name"] for p in store.list_presets()}
    assert "good" in names
    assert "bad" not in names


def test_shipped_presets_are_valid():
    """Every shipped preset under configs/ must pass validation."""
    from pathlib import Path

    configs_dir = Path(__file__).resolve().parent.parent / "configs"
    files = list(configs_dir.glob("*.json"))
    assert files, "expected shipped presets under configs/"
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        validate_config(data)
