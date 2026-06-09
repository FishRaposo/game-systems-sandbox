import uvicorn
from fastapi import FastAPI
from pydantic import BaseModel
from shared_core.database import DatabaseManager
from shared_core.errors import BaseApplicationError, application_error_handler
from shared_core.health import check_health
from shared_core.logging import setup_logging
from shared_core.redis import RedisManager

from .config import AppConfig
from .bridge import calculate_xp, roll_loot_table, simulate_combat, simulate_monte_carlo

config = AppConfig()
setup_logging(level=config.LOG_LEVEL, service_name=config.APP_NAME)

app = FastAPI(title=config.APP_NAME, version="0.1.0")

db_manager = DatabaseManager(config.DATABASE_URL)
redis_manager = RedisManager(config.REDIS_URL)

app.add_exception_handler(BaseApplicationError, application_error_handler)


class FighterInput(BaseModel):
    name: str
    hp: int
    attack: int
    defense: int = 0
    critRate: float = 0.0
    dodgeRate: float = 0.0


class CombatRequest(BaseModel):
    attacker: FighterInput
    defender: FighterInput


class MonteCarloRequest(BaseModel):
    f1: FighterInput
    f2: FighterInput
    iterations: int = 1000


class LootRequest(BaseModel):
    table: list[dict]


class XpRequest(BaseModel):
    level: float


@app.get("/health")
def health_check():
    return check_health(db_manager, redis_manager, config.APP_NAME)


@app.post("/simulate/combat")
def run_combat(req: CombatRequest):
    result = simulate_combat(req.attacker.model_dump(), req.defender.model_dump())
    return result


@app.post("/simulate/monte-carlo")
def run_monte_carlo(req: MonteCarloRequest):
    result = simulate_monte_carlo(
        req.f1.model_dump(), req.f2.model_dump(), req.iterations
    )
    return result


@app.post("/simulate/loot")
def run_loot(req: LootRequest):
    result = roll_loot_table(req.table)
    return result


@app.post("/simulate/xp")
def run_xp(req: XpRequest):
    result = calculate_xp(req.level)
    return result


if __name__ == "__main__":
    uvicorn.run("src.main:app", host="0.0.0.0", port=8000, reload=config.DEBUG)
