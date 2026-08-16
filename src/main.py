"""Game Systems Sandbox — FastAPI bridge over the TypeScript simulators.

Exposes every simulator (combat, monte-carlo, loot, xp, economy), an A/B balance
comparison, a JSON preset library, and config import/export. Each simulation run
optionally publishes best-effort telemetry through a configured HTTP adapter and is
recorded to a run history (local SQLite by default, PostgreSQL as an opt-in, with an
in-memory fallback).

Runs fully offline: no API keys, external database, broker, or network are required. The
only runtime dependency for the simulator endpoints is a Node.js/`tsx` runtime
to execute the TypeScript runners.
"""

from __future__ import annotations

import hashlib
import json
import time
from contextlib import asynccontextmanager
from typing import Any, Optional, cast

import uvicorn
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from loguru import logger
from pydantic import BaseModel, Field, FiniteFloat, field_validator, model_validator

from src import bridge
from src.config import AppConfig
from src.db import RunHistory, probe_database
from src.errors import (
    BaseApplicationError,
    application_error_handler,
)
from src.internal.vendor_core.database import DatabaseManager
from src.internal.vendor_core.logging import RequestLoggingMiddleware, setup_logging
from src.presets import PresetStore, export_config, import_config
from src.runtime import RedisAdapter, check_runtime_health
from src.telemetry import TelemetryEmitter

config = AppConfig()
setup_logging(level=config.LOG_LEVEL, service_name=config.APP_NAME)

db_manager = DatabaseManager(config.DATABASE_URL)
redis_manager = RedisAdapter(config.REDIS_URL, enabled=config.REDIS_ENABLED)
presets = PresetStore(config.PRESETS_DIR)
run_history = RunHistory(config)
telemetry = TelemetryEmitter(
    endpoint=config.TELEMETRY_ENDPOINT,
    enabled=config.TELEMETRY_ENABLED,
    user_id=config.APP_NAME,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Probe the DB once; fall back to in-memory run history if unreachable.
    probe_database(config)
    logger.info(f"Startup complete — {config.APP_NAME} ready")
    yield
    await telemetry.close()


app = FastAPI(title=config.APP_NAME, version="0.2.0", lifespan=lifespan)

app.add_exception_handler(BaseApplicationError, cast(Any, application_error_handler))
app.add_middleware(RequestLoggingMiddleware)

origins = [o.strip() for o in config.CORS_ALLOWED_ORIGINS.split(",") if o.strip()]
if origins:
    # With a wildcard origin, credentialed CORS would let Starlette reflect the
    # Origin and allow credentialed cross-origin requests. The app uses no
    # cookies, so only enable credentials when origins are explicitly listed.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=origins != ["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

start_time = time.time()


# --------------------------------------------------------------------------- #
# Request / response models
# --------------------------------------------------------------------------- #
class FighterInput(BaseModel):
    name: str
    hp: int = Field(gt=0)
    attack: int = Field(ge=0)
    defense: int = 0
    critRate: FiniteFloat = Field(default=0.0, ge=0.0, le=1.0)
    dodgeRate: FiniteFloat = Field(default=0.0, ge=0.0, le=1.0)


class CombatRequest(BaseModel):
    attacker: FighterInput
    defender: FighterInput
    seed: Optional[int] = None


class MonteCarloRequest(BaseModel):
    f1: FighterInput
    f2: FighterInput
    iterations: int = Field(default=1000, gt=0, le=100_000)
    seed: Optional[int] = None


class LootItemInput(BaseModel):
    id: str
    chance: FiniteFloat = Field(ge=0.0, le=1.0)

    @field_validator("id")
    @classmethod
    def reserved_id_is_not_a_loot_item(cls, value: str) -> str:
        if value == "__none__":
            raise ValueError('Loot item id "__none__" is reserved')
        return value


class LootRequest(BaseModel):
    table: list[LootItemInput]
    rolls: int = Field(default=1, gt=0, le=1_000_000)
    seed: Optional[int] = None

    @model_validator(mode="after")
    def total_probability_is_valid(self) -> "LootRequest":
        if sum(item.chance for item in self.table) > 1.0 + 1e-12:
            raise ValueError("Loot item chances must sum to at most 1")
        return self


class XpRequest(BaseModel):
    level: FiniteFloat = Field(gt=0)
    base: Optional[FiniteFloat] = Field(default=None, gt=0)
    exponent: Optional[FiniteFloat] = Field(default=None, gt=0)
    max_level: Optional[int] = Field(default=None, gt=0, le=1000)


class EconomyConfigInput(BaseModel):
    players: int = Field(gt=0)
    startingGold: FiniteFloat = Field(ge=0)
    goldPerRound: FiniteFloat = Field(ge=0)
    flatSinkPerRound: FiniteFloat = Field(ge=0)
    taxRate: FiniteFloat = Field(ge=0.0, le=1.0)
    volatility: FiniteFloat = Field(default=0.0, ge=0.0, le=1.0)
    goodsSupply: Optional[FiniteFloat] = Field(default=None, gt=0)


class EconomyRequest(BaseModel):
    config: EconomyConfigInput
    rounds: int = Field(default=50, gt=0, le=10_000)
    seed: Optional[int] = None


class BalanceSideInput(BaseModel):
    label: str
    f1: FighterInput
    f2: FighterInput


class BalanceCompareRequest(BaseModel):
    a: BalanceSideInput
    b: BalanceSideInput
    iterations: int = Field(default=1000, gt=0, le=100_000)
    seed: Optional[int] = None


class PresetSaveRequest(BaseModel):
    name: str
    kind: str
    description: str = ""
    params: dict[str, Any]


class ConfigImportRequest(BaseModel):
    config: dict[str, Any]


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _bridge_kwargs() -> dict[str, Any]:
    return {
        # Empty TSX_COMMAND -> let the bridge auto-detect the fastest runner.
        "tsx_command": config.TSX_COMMAND or None,
        "timeout": config.SIM_TIMEOUT_SECONDS,
    }


async def _emit(event: str, properties: dict[str, Any]) -> None:
    await telemetry.emit(event, properties)


def _record_run(
    kind: str,
    request: dict[str, Any],
    summary: dict[str, Any],
    started_at: float,
) -> None:
    """Persist additive diagnostic metadata without changing API response bodies."""
    canonical_request = json.dumps(
        request, sort_keys=True, separators=(",", ":"), allow_nan=False
    )
    summary["metadata"] = {
        "seed": request.get("seed"),
        "simulator_kind": kind,
        "config_hash": hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
        "duration_ms": round((time.perf_counter() - started_at) * 1000, 3),
        "backend": run_history.backend_status,
    }
    run_history.record(kind, summary)


# --------------------------------------------------------------------------- #
# Health
# --------------------------------------------------------------------------- #
@app.get("/health")
def health_check():
    result = check_runtime_health(db_manager, redis_manager, config.APP_NAME)
    result["version"] = "0.2.0"
    result["uptime_seconds"] = round(time.time() - start_time, 2)
    return result


@app.get("/health/worker")
def worker_health():
    try:
        from src.worker import celery_app

        inspect = celery_app.control.inspect()
        result = inspect.ping()
        workers_online = list(result.keys()) if result else []
        return {
            "status": "healthy" if workers_online else "degraded",
            "workers": workers_online,
        }
    except Exception:
        return {
            "status": "degraded",
            "workers": [],
            "error": "Cannot connect to Celery broker",
        }


# --------------------------------------------------------------------------- #
# Simulators
# --------------------------------------------------------------------------- #
@app.post("/simulate/combat")
async def run_combat(req: CombatRequest):
    result = bridge.simulate_combat(
        req.attacker.model_dump(),
        req.defender.model_dump(),
        seed=req.seed,
        **_bridge_kwargs(),
    )
    await _emit("simulation.combat", {"seed": req.seed})
    return result


@app.post("/simulate/monte-carlo")
async def run_monte_carlo(req: MonteCarloRequest):
    started_at = time.perf_counter()
    result = bridge.simulate_monte_carlo(
        req.f1.model_dump(),
        req.f2.model_dump(),
        req.iterations,
        seed=req.seed,
        **_bridge_kwargs(),
    )
    _record_run(
        "monte-carlo",
        req.model_dump(),
        {
            "iterations": req.iterations,
            "win_rate_f1": result.get("win_rate_f1"),
            "f1": req.f1.name,
            "f2": req.f2.name,
        },
        started_at,
    )
    await _emit(
        "simulation.monte_carlo",
        {"iterations": req.iterations, "win_rate_f1": result.get("win_rate_f1")},
    )
    return result


@app.post("/simulate/loot")
async def run_loot(req: LootRequest):
    result = bridge.roll_loot_table(
        [item.model_dump() for item in req.table],
        rolls=req.rolls,
        seed=req.seed,
        **_bridge_kwargs(),
    )
    await _emit("simulation.loot", {"rolls": req.rolls})
    return result


@app.post("/simulate/xp")
async def run_xp(req: XpRequest):
    result = bridge.calculate_xp(
        req.level,
        base=req.base,
        exponent=req.exponent,
        max_level=req.max_level,
        **_bridge_kwargs(),
    )
    await _emit("simulation.xp", {"level": req.level})
    return result


@app.post("/simulate/economy")
async def run_economy(req: EconomyRequest):
    started_at = time.perf_counter()
    result = bridge.simulate_economy(
        req.config.model_dump(exclude_none=True),
        rounds=req.rounds,
        seed=req.seed,
        **_bridge_kwargs(),
    )
    _record_run(
        "economy",
        req.model_dump(),
        {
            "rounds": req.rounds,
            "total_inflation": result.get("totalInflation"),
            "net_flow": result.get("netFlow"),
        },
        started_at,
    )
    await _emit(
        "simulation.economy",
        {"rounds": req.rounds, "total_inflation": result.get("totalInflation")},
    )
    return result


@app.post("/balance/compare")
async def balance_compare(req: BalanceCompareRequest):
    started_at = time.perf_counter()
    result = bridge.compare_balance(
        req.a.model_dump(),
        req.b.model_dump(),
        iterations=req.iterations,
        seed=req.seed,
        **_bridge_kwargs(),
    )
    _record_run(
        "balance",
        req.model_dump(),
        {
            "iterations": req.iterations,
            "a": req.a.label,
            "b": req.b.label,
            "win_rate_delta": result.get("diff", {}).get("winRateF1"),
        },
        started_at,
    )
    await _emit(
        "simulation.balance_compare",
        {"iterations": req.iterations, "verdict": result.get("verdict")},
    )
    return result


# --------------------------------------------------------------------------- #
# Presets + config import/export
# --------------------------------------------------------------------------- #
@app.get("/presets")
def list_presets():
    return {"presets": presets.list_presets()}


@app.get("/presets/{name}")
def get_preset(name: str):
    return presets.get_preset(name)


@app.post("/presets")
def save_preset(req: PresetSaveRequest):
    stored = presets.save_preset(req.model_dump())
    return {"status": "saved", "preset": stored}


@app.post("/config/export", response_class=PlainTextResponse)
def config_export(req: ConfigImportRequest):
    return export_config(req.config)


@app.post("/config/import")
def config_import(req: ConfigImportRequest):
    normalized = import_config(req.config)
    return {"status": "valid", "config": normalized}


# --------------------------------------------------------------------------- #
# Run history (what a dashboard "recent activity" panel would read)
# --------------------------------------------------------------------------- #
@app.get("/runs")
def list_runs(limit: int = Query(50, ge=1, le=500)):
    return {"runs": run_history.recent(limit)}


if __name__ == "__main__":
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=config.DEBUG)
