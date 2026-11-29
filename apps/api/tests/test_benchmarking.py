import asyncio
from typing import Any, cast

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from archsentinel.config import settings
from archsentinel.database import Base
from archsentinel.models import BenchmarkEvaluation
from archsentinel.providers.deepseek import ProviderResult, ProviderUsage
from archsentinel.services import benchmarking
from archsentinel.services.benchmarking import EvidenceCitation, ModelEvaluationOutput, ModelFinding
from archsentinel.services.pricing import PricingCatalog, calculate_cost


def catalog() -> PricingCatalog:
    return PricingCatalog.load(settings.resolved_pricing_file)


def test_token_cost_uses_configured_peak_and_cache_rates() -> None:
    result = calculate_cost(
        catalog(),
        "deepseek-flash",
        input_tokens=1_000_000,
        cached_input_tokens=250_000,
        output_tokens=100_000,
        force_period="peak",
    )
    assert result.input_cache_hit_usd == pytest.approx(0.0015)
    assert result.input_cache_miss_usd == pytest.approx(0.225)
    assert result.output_usd == pytest.approx(0.12)
    assert result.total_usd == pytest.approx(0.3465)


def test_preflight_enforces_budget_and_request_limit(tmp_path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'benchmark.db'}")
    Base.metadata.create_all(engine)
    maker = sessionmaker(bind=engine, expire_on_commit=False)
    with maker() as session:
        with pytest.raises(ValueError, match="budget"):
            benchmarking.create_run(
                session,
                name="too small",
                model_ids=["deepseek-v4-pro"],
                strategies=["direct", "evidence_grounded"],
                case_ids=["api-001", "api-002"],
                budget_usd=0.000001,
                max_requests=4,
                output_token_limit=1200,
                pricing=catalog(),
            )
        with pytest.raises(ValueError, match="maximum requests"):
            benchmarking.create_run(
                session,
                name="too many",
                model_ids=["deepseek-flash"],
                strategies=["direct", "evidence_grounded"],
                case_ids=["api-001", "api-002"],
                budget_usd=2,
                max_requests=3,
                output_token_limit=1200,
                pricing=catalog(),
            )


def test_evidence_citations_validate_real_file_and_lines() -> None:
    case = next(item for item in benchmarking.load_dataset()["cases"] if item["id"] == "drift-001")
    supplied = benchmarking.evidence_bundle(case)
    assert benchmarking.validate_citation(
        EvidenceCitation(path="api/orders.py", line_start=2, line_end=2), supplied
    )
    assert not benchmarking.validate_citation(
        EvidenceCitation(path="api/orders.py", line_start=200, line_end=200), supplied
    )
    assert not benchmarking.validate_citation(EvidenceCitation(path="invented.py"), supplied)


class FakeProvider:
    async def complete_json(self, **_: Any) -> ProviderResult[ModelEvaluationOutput]:
        output = ModelEvaluationOutput(
            findings=[
                ModelFinding(
                    finding_type="removed_endpoint",
                    title="Endpoint removed",
                    severity="high",
                    summary="The supported inventory operation is absent from the current contract.",
                    confidence=0.95,
                    citations=[],
                )
            ],
            recommendations=["Version the contract."],
            evidence_references=[],
            limitations=["Direct strategy has no repository evidence."],
            requires_human_review=False,
        )
        return ProviderResult(
            output=output,
            usage=ProviderUsage(input_tokens=100, cached_input_tokens=0, output_tokens=40, total_tokens=140),
            latency_ms=25,
            response_id="mock-response",
            resolved_model="deepseek-flash",
            finish_reason="stop",
        )

    async def aclose(self) -> None:
        return None


def test_result_persistence_and_metrics(monkeypatch, tmp_path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'persist.db'}")
    Base.metadata.create_all(engine)
    maker = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr(benchmarking, "SessionLocal", maker)
    with maker() as session:
        run = benchmarking.create_run(
            session,
            name="mock run",
            model_ids=["deepseek-flash"],
            strategies=["direct"],
            case_ids=["api-001"],
            budget_usd=2,
            max_requests=1,
            output_token_limit=1200,
            pricing=catalog(),
        )
        run_id = run.id
    asyncio.run(
        benchmarking.execute_run(
            run_id,
            provider=cast(Any, FakeProvider()),
            pricing=catalog(),
        )
    )
    with maker() as session:
        evaluation = session.scalar(select(BenchmarkEvaluation).where(BenchmarkEvaluation.run_id == run_id))
        assert evaluation is not None
        assert evaluation.status == "completed"
        assert evaluation.metrics_json["precision"] == 1.0
        assert evaluation.metrics_json["recall"] == 1.0
        assert evaluation.response_json["response_id"] == "mock-response"
        assert evaluation.cost_kind == "calculated_from_provider_usage"
