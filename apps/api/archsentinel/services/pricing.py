from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime, time
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class RatePair(BaseModel):
    off_peak: float = Field(ge=0)
    peak: float = Field(ge=0)


class ModelPricing(BaseModel):
    display_name: str
    input_cache_hit: RatePair
    input_cache_miss: RatePair
    output: RatePair


class PeakWindow(BaseModel):
    days: list[int]
    start: str
    end: str


class PricingCatalog(BaseModel):
    model_config = ConfigDict(extra="forbid")

    currency: Literal["USD"]
    unit_tokens: int = Field(gt=0)
    effective_date: str
    retrieved_date: str
    source: str
    peak_windows_utc: list[PeakWindow]
    models: dict[str, ModelPricing]

    @classmethod
    def load(cls, path: Path) -> PricingCatalog:
        return cls.model_validate(json.loads(path.read_text(encoding="utf-8")))

    def period_at(self, moment: datetime | None = None) -> Literal["peak", "off_peak"]:
        value = (moment or datetime.now(UTC)).astimezone(UTC)
        current = value.time().replace(tzinfo=None)
        for window in self.peak_windows_utc:
            if value.weekday() not in window.days:
                continue
            start = time.fromisoformat(window.start)
            end = time.fromisoformat(window.end)
            if start <= current < end:
                return "peak"
        return "off_peak"


@dataclass(frozen=True, slots=True)
class CostBreakdown:
    total_usd: float
    input_cache_hit_usd: float
    input_cache_miss_usd: float
    output_usd: float
    period: Literal["peak", "off_peak"]
    pricing_effective_date: str


def calculate_cost(
    catalog: PricingCatalog,
    model_id: str,
    *,
    input_tokens: int,
    cached_input_tokens: int,
    output_tokens: int,
    moment: datetime | None = None,
    force_period: Literal["peak", "off_peak"] | None = None,
) -> CostBreakdown:
    if model_id not in catalog.models:
        raise ValueError(f"No pricing configured for model {model_id!r}")
    if min(input_tokens, cached_input_tokens, output_tokens) < 0 or cached_input_tokens > input_tokens:
        raise ValueError("Invalid token counts")
    period = force_period or catalog.period_at(moment)
    pricing = catalog.models[model_id]
    unit = catalog.unit_tokens
    cache_hit = cached_input_tokens / unit * getattr(pricing.input_cache_hit, period)
    cache_miss = (input_tokens - cached_input_tokens) / unit * getattr(pricing.input_cache_miss, period)
    output = output_tokens / unit * getattr(pricing.output, period)
    return CostBreakdown(
        total_usd=cache_hit + cache_miss + output,
        input_cache_hit_usd=cache_hit,
        input_cache_miss_usd=cache_miss,
        output_usd=output,
        period=period,
        pricing_effective_date=catalog.effective_date,
    )


def conservative_request_cost(
    catalog: PricingCatalog, model_id: str, *, estimated_input_tokens: int, max_output_tokens: int
) -> float:
    return calculate_cost(
        catalog,
        model_id,
        input_tokens=estimated_input_tokens,
        cached_input_tokens=0,
        output_tokens=max_output_tokens,
        force_period="peak",
    ).total_usd
