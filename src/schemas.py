"""Shared request schemas for API routes, presets, and config import/export."""

from __future__ import annotations

from typing import Any

from pydantic import (
    AliasChoices,
    BaseModel,
    Field,
    FiniteFloat,
    field_validator,
    model_validator,
)
from pydantic import (
    ValidationError as PydanticValidationError,
)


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
    seed: int | None = None


class MonteCarloRequest(BaseModel):
    f1: FighterInput
    f2: FighterInput
    iterations: int = Field(default=1000, gt=0, le=100_000)
    seed: int | None = None


class LootItemInput(BaseModel):
    id: str = Field(min_length=1)
    chance: FiniteFloat = Field(ge=0.0, le=1.0)

    @field_validator("id")
    @classmethod
    def reserved_id_is_not_a_loot_item(cls, value: str) -> str:
        if value == "__none__":
            raise ValueError('Loot item id "__none__" is reserved')
        return value


class LootRequest(BaseModel):
    table: list[LootItemInput] = Field(min_length=1)
    rolls: int = Field(default=1, gt=0, le=1_000_000)
    seed: int | None = None

    @model_validator(mode="after")
    def total_probability_is_valid(self) -> "LootRequest":
        if sum(item.chance for item in self.table) > 1.0 + 1e-12:
            raise ValueError("Loot item chances must sum to at most 1")
        return self


class XpRequest(BaseModel):
    level: FiniteFloat = Field(gt=0)
    base: FiniteFloat | None = Field(default=None, gt=0)
    exponent: FiniteFloat | None = Field(default=None, gt=0)
    max_level: int | None = Field(
        default=None,
        gt=0,
        le=1000,
        validation_alias=AliasChoices("max_level", "maxLevel"),
    )


class EconomyConfigInput(BaseModel):
    players: int = Field(gt=0)
    startingGold: FiniteFloat = Field(ge=0)
    goldPerRound: FiniteFloat = Field(ge=0)
    flatSinkPerRound: FiniteFloat = Field(ge=0)
    taxRate: FiniteFloat = Field(ge=0.0, le=1.0)
    volatility: FiniteFloat = Field(default=0.0, ge=0.0, le=1.0)
    goodsSupply: FiniteFloat | None = Field(default=None, gt=0)


class EconomyRequest(BaseModel):
    config: EconomyConfigInput
    rounds: int = Field(default=50, gt=0, le=10_000)
    seed: int | None = None


class BalanceSideInput(BaseModel):
    label: str = Field(min_length=1)
    f1: FighterInput
    f2: FighterInput


class BalanceCompareRequest(BaseModel):
    a: BalanceSideInput
    b: BalanceSideInput
    iterations: int = Field(default=1000, gt=0, le=100_000)
    seed: int | None = None


SIMULATOR_REQUEST_MODELS: dict[str, type[BaseModel]] = {
    "monte-carlo": MonteCarloRequest,
    "loot": LootRequest,
    "xp": XpRequest,
    "economy": EconomyRequest,
    "balance": BalanceCompareRequest,
}


def validate_simulator_params(kind: str, params: dict[str, Any]) -> None:
    """Validate config params with the same model used by the matching route.

    Historical ``combat`` presets describe a multi-round matchup using ``f1`` /
    ``f2`` while the single-round route uses ``attacker`` / ``defender``. Both
    are shipped contracts, so select the corresponding existing request model.
    """
    if kind == "combat":
        model = (
            CombatRequest
            if {"attacker", "defender"} <= params.keys()
            else MonteCarloRequest
        )
    else:
        model = SIMULATOR_REQUEST_MODELS[kind]
    model.model_validate(params)


__all__ = [
    "BalanceCompareRequest",
    "CombatRequest",
    "EconomyRequest",
    "LootRequest",
    "MonteCarloRequest",
    "PydanticValidationError",
    "XpRequest",
    "validate_simulator_params",
]
