from __future__ import annotations

import json
import math
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import SessionLocal
from ..models import BenchmarkEvaluation, BenchmarkRun
from ..providers import DeepSeekProvider, ProviderError
from .metrics import classification_metrics
from .pricing import PricingCatalog, calculate_cost, conservative_request_cost

Strategy = Literal["direct", "evidence_grounded"]


class EvidenceCitation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str = Field(min_length=1)
    line_start: int | None = Field(default=None, ge=1)
    line_end: int | None = Field(default=None, ge=1)


class ModelFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")

    finding_type: str = Field(min_length=2, max_length=100, pattern=r"^[a-z0-9_]+$")
    title: str = Field(min_length=3, max_length=240)
    severity: Literal["critical", "high", "medium", "low", "info"]
    summary: str = Field(min_length=5, max_length=2_000)
    confidence: float = Field(ge=0, le=1)
    citations: list[EvidenceCitation] = Field(default_factory=list, max_length=20)


class ModelEvaluationOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    findings: list[ModelFinding] = Field(default_factory=list, max_length=30)
    recommendations: list[str] = Field(default_factory=list, max_length=20)
    evidence_references: list[EvidenceCitation] = Field(default_factory=list, max_length=30)
    limitations: list[str] = Field(default_factory=list, max_length=20)
    requires_human_review: bool


def load_dataset() -> dict[str, Any]:
    path = settings.workspace_root / "benchmarks" / "datasets" / "architecture-v1.json"
    return json.loads(path.read_text(encoding="utf-8"))


def load_answers() -> dict[str, dict[str, Any]]:
    path = settings.workspace_root / "benchmarks" / "reference_answers" / "architecture-v1.answers.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    return {item["id"]: item for item in data["answers"]}


def _case_map() -> dict[str, dict[str, Any]]:
    return {case["id"]: case for case in load_dataset()["cases"]}


def _fixture_root() -> Path:
    return settings.workspace_root / "demo" / "fixtures" / "forgecommerce"


def _safe_evidence_path(relative_path: str) -> Path:
    root = _fixture_root().resolve(strict=True)
    path = (root / relative_path).resolve(strict=True)
    if not path.is_file() or not path.is_relative_to(root) or path.is_symlink():
        raise ValueError(f"Unsafe benchmark evidence path: {relative_path}")
    return path


def _line_excerpt(path: Path, start: int | None, end: int | None) -> str:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if not lines:
        return ""
    first = max(1, start or 1)
    last = min(len(lines), end or min(len(lines), first + 79))
    return "\n".join(f"{number}: {lines[number - 1]}" for number in range(first, last + 1))


def evidence_bundle(case: dict[str, Any]) -> list[dict[str, Any]]:
    bundle = []
    for reference in case.get("evidence_refs", []):
        path = _safe_evidence_path(reference["path"])
        bundle.append(
            {
                "path": reference["path"],
                "line_start": reference.get("line_start"),
                "line_end": reference.get("line_end"),
                "content": _line_excerpt(path, reference.get("line_start"), reference.get("line_end")),
            }
        )
    return bundle


def build_prompts(case: dict[str, Any], strategy: Strategy) -> tuple[str, str]:
    schema = ModelEvaluationOutput.model_json_schema()
    system = (
        "You are evaluating a software architecture scenario. Return only one JSON object matching the supplied "
        "schema. Evaluate the final answer only; do not include private reasoning or chain-of-thought. Use concise "
        "snake_case finding_type labels. Do not invent citations. If evidence is absent or insufficient, state that "
        "in limitations and lower confidence.\nJSON schema:\n" + json.dumps(schema, separators=(",", ":"))
    )
    prompt: dict[str, Any] = {
        "case_id": case["id"],
        "category": case["category"],
        "difficulty": case["difficulty"],
        "scenario": case["scenario"],
        "rubric": case["rubric"],
        "instructions": (
            "Identify architecture findings, recommend actions, and cite only supplied evidence using exact paths "
            "and line ranges. An empty findings list is valid when no violation is supported."
        ),
    }
    if strategy == "evidence_grounded":
        prompt["repository_evidence"] = evidence_bundle(case)
    else:
        prompt["repository_evidence"] = []
        prompt["evidence_notice"] = "Direct strategy: no repository evidence is supplied."
    return system, json.dumps(prompt, indent=2)


def estimate_tokens(text: str) -> int:
    return max(1, math.ceil(len(text) / 4))


def validate_citation(citation: EvidenceCitation, supplied: list[dict[str, Any]]) -> bool:
    reference = next((item for item in supplied if item["path"] == citation.path), None)
    if reference is None:
        return False
    try:
        path = _safe_evidence_path(citation.path)
    except (FileNotFoundError, ValueError):
        return False
    line_count = len(path.read_text(encoding="utf-8", errors="replace").splitlines())
    if citation.line_start is None and citation.line_end is None:
        return True
    if citation.line_start is None or citation.line_end is None:
        return False
    if citation.line_end < citation.line_start or citation.line_end > line_count:
        return False
    allowed_start = reference.get("line_start")
    allowed_end = reference.get("line_end")
    if allowed_start is not None and citation.line_start < allowed_start:
        return False
    if allowed_end is not None and citation.line_end > allowed_end:
        return False
    return True


def grade_output(case: dict[str, Any], output: ModelEvaluationOutput) -> dict[str, Any]:
    answer = load_answers()[case["answer_key_ref"]]
    expected = set(answer["expected_findings"])
    predicted = {finding.finding_type for finding in output.findings}
    classification = classification_metrics(expected, predicted)
    citations = [citation for finding in output.findings for citation in finding.citations]
    citations.extend(output.evidence_references)
    unique_citations = {json.dumps(item.model_dump(), sort_keys=True): item for item in citations}
    supplied = evidence_bundle(case)
    valid_count = sum(validate_citation(item, supplied) for item in unique_citations.values())
    citation_score = valid_count / len(unique_citations) if unique_citations else (1.0 if not supplied else 0.0)
    unsupported = classification.false_positives / len(predicted) if predicted else 0.0
    return {
        "precision": classification.precision,
        "recall": classification.recall,
        "f1": classification.f1,
        "true_positives": classification.true_positives,
        "false_positives": classification.false_positives,
        "false_negatives": classification.false_negatives,
        "citation_validity": citation_score,
        "valid_citations": valid_count,
        "submitted_citations": len(unique_citations),
        "unsupported_claim_rate": unsupported,
        "schema_compliance": 1.0,
        "human_review_required": case["category"] == "Architecture Decision Quality" or output.requires_human_review,
    }


def preflight(
    *,
    model_ids: list[str],
    strategies: list[Strategy],
    case_ids: list[str],
    max_output_tokens: int,
    pricing: PricingCatalog,
) -> dict[str, Any]:
    cases = _case_map()
    unknown = sorted(set(case_ids) - cases.keys())
    if unknown:
        raise ValueError(f"Unknown benchmark cases: {', '.join(unknown)}")
    unknown_models = sorted(set(model_ids) - pricing.models.keys())
    if unknown_models:
        raise ValueError(f"Models lack pricing configuration: {', '.join(unknown_models)}")
    requests = []
    total = 0.0
    for case_id in case_ids:
        for model_id in model_ids:
            for strategy in strategies:
                system, user = build_prompts(cases[case_id], strategy)
                input_tokens = estimate_tokens(system + user)
                maximum = conservative_request_cost(
                    pricing, model_id, estimated_input_tokens=input_tokens, max_output_tokens=max_output_tokens
                )
                total += maximum
                requests.append(
                    {
                        "case_id": case_id,
                        "model_id": model_id,
                        "strategy": strategy,
                        "estimated_input_tokens": input_tokens,
                        "maximum_cost_usd": maximum,
                    }
                )
    return {
        "request_count": len(requests),
        "maximum_estimated_cost_usd": total,
        "pricing_period": "peak (conservative)",
        "pricing_effective_date": pricing.effective_date,
        "requests": requests,
    }


def create_run(
    session: Session,
    *,
    name: str,
    model_ids: list[str],
    strategies: list[Strategy],
    case_ids: list[str],
    budget_usd: float,
    max_requests: int,
    output_token_limit: int,
    pricing: PricingCatalog,
) -> BenchmarkRun:
    plan = preflight(
        model_ids=model_ids,
        strategies=strategies,
        case_ids=case_ids,
        max_output_tokens=output_token_limit,
        pricing=pricing,
    )
    if plan["request_count"] > max_requests:
        raise ValueError("Experiment exceeds maximum requests")
    if plan["maximum_estimated_cost_usd"] > budget_usd:
        raise ValueError("Conservative preflight estimate exceeds the configured budget")
    run_id = f"deepseek-{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:8]}"
    run = BenchmarkRun(
        id=run_id,
        name=name,
        provider="deepseek",
        model_id=",".join(model_ids),
        strategy=",".join(strategies),
        status="pending",
        is_fixture=False,
        completed_cases=0,
        total_cases=plan["request_count"],
        configuration_json={
            "dataset": "architecture-v1",
            "case_ids": case_ids,
            "model_ids": model_ids,
            "strategies": strategies,
            "preflight": plan,
        },
        budget_usd=budget_usd,
        max_requests=max_requests,
        output_token_limit=output_token_limit,
        spent_cost_usd=0.0,
        results_json=[],
    )
    session.add(run)
    cases = _case_map()
    for index, request in enumerate(plan["requests"], start=1):
        session.add(
            BenchmarkEvaluation(
                id=f"{run_id}:{request['case_id']}:{request['model_id']}:{request['strategy']}",
                run_id=run_id,
                case_id=request["case_id"],
                category=cases[request["case_id"]]["category"],
                model_id=request["model_id"],
                strategy=request["strategy"],
                status="pending",
                request_index=index,
                metrics_json={},
            )
        )
    session.commit()
    session.refresh(run)
    return run


def _aggregate_run(session: Session, run: BenchmarkRun) -> None:
    evaluations = list(
        session.scalars(
            select(BenchmarkEvaluation)
            .where(BenchmarkEvaluation.run_id == run.id)
            .order_by(BenchmarkEvaluation.request_index)
        )
    )
    completed = [item for item in evaluations if item.status == "completed"]
    failed = [item for item in evaluations if item.status == "failed"]
    metrics = [item.metrics_json for item in completed]

    def average(name: str) -> float | None:
        values = [float(item[name]) for item in metrics if item.get(name) is not None]
        return sum(values) / len(values) if values else None

    run.completed_cases = len(completed)
    run.precision = average("precision")
    run.recall = average("recall")
    run.f1 = average("f1")
    run.citation_validity = average("citation_validity")
    run.structured_compliance = len(completed) / len(evaluations) if evaluations else None
    run.latency_ms = sum(item.latency_ms or 0 for item in completed)
    run.tokens = sum((item.input_tokens or 0) + (item.output_tokens or 0) for item in completed)
    run.estimated_cost_usd = sum(item.cost_usd or 0 for item in completed)
    run.spent_cost_usd = run.estimated_cost_usd or 0.0
    by_category: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in completed:
        by_category[item.category].append(item.metrics_json)
    run.results_json = [
        {
            "category": category,
            "completed": len(items),
            "f1": sum(float(value.get("f1", 0)) for value in items) / len(items),
            "citation_validity": sum(float(value.get("citation_validity", 0)) for value in items) / len(items),
            "unsupported_claim_rate": sum(float(value.get("unsupported_claim_rate", 0)) for value in items)
            / len(items),
        }
        for category, items in sorted(by_category.items())
    ]
    if len(completed) + len(failed) == len(evaluations):
        run.status = "completed_with_errors" if failed else "completed"
    run.updated_at = datetime.now(UTC)


async def execute_run(
    run_id: str,
    *,
    provider: DeepSeekProvider | None = None,
    pricing: PricingCatalog | None = None,
) -> None:
    catalog = pricing or PricingCatalog.load(settings.resolved_pricing_file)
    owns_provider = provider is None
    if provider is None:
        if settings.deepseek_api_key is None:
            raise RuntimeError("DEEPSEEK_API_KEY is not configured")
        provider = DeepSeekProvider(
            api_key=settings.deepseek_api_key.get_secret_value(),
            base_url=settings.deepseek_base_url,
            timeout_seconds=settings.deepseek_timeout_seconds,
            max_retries=settings.deepseek_max_retries,
        )
    cases = _case_map()
    try:
        with SessionLocal() as session:
            run = session.get(BenchmarkRun, run_id)
            if run is None:
                raise ValueError("Benchmark run not found")
            run.status = "running"
            run.error_message = None
            run.updated_at = datetime.now(UTC)
            session.commit()
            evaluations = list(
                session.scalars(
                    select(BenchmarkEvaluation)
                    .where(BenchmarkEvaluation.run_id == run_id)
                    .order_by(BenchmarkEvaluation.request_index)
                )
            )
            for evaluation in evaluations:
                if evaluation.status == "completed":
                    continue
                if evaluation.request_index > run.max_requests:
                    run.status = "budget_stopped"
                    run.error_message = "Maximum request limit reached"
                    break
                case = cases[evaluation.case_id]
                system, user = build_prompts(case, evaluation.strategy)  # type: ignore[arg-type]
                estimated_next = conservative_request_cost(
                    catalog,
                    evaluation.model_id,
                    estimated_input_tokens=estimate_tokens(system + user),
                    max_output_tokens=run.output_token_limit,
                )
                if run.spent_cost_usd + estimated_next > run.budget_usd:
                    run.status = "budget_stopped"
                    run.error_message = "Hard budget stop before next request"
                    break
                evaluation.status = "running"
                evaluation.started_at = datetime.now(UTC)
                session.commit()
                try:
                    result = await provider.complete_json(
                        model=evaluation.model_id,
                        system_prompt=system,
                        user_prompt=user,
                        response_model=ModelEvaluationOutput,
                        max_output_tokens=run.output_token_limit,
                    )
                    cost = calculate_cost(
                        catalog,
                        evaluation.model_id,
                        input_tokens=result.usage.input_tokens,
                        cached_input_tokens=result.usage.cached_input_tokens,
                        output_tokens=result.usage.output_tokens,
                    )
                    metrics = grade_output(case, result.output)
                    evaluation.status = "completed"
                    evaluation.input_tokens = result.usage.input_tokens
                    evaluation.cached_input_tokens = result.usage.cached_input_tokens
                    evaluation.output_tokens = result.usage.output_tokens
                    evaluation.latency_ms = result.latency_ms
                    evaluation.cost_usd = cost.total_usd
                    evaluation.cost_kind = "calculated_from_provider_usage"
                    evaluation.response_json = {
                        "final": result.output.model_dump(mode="json"),
                        "response_id": result.response_id,
                        "resolved_model": result.resolved_model,
                        "finish_reason": result.finish_reason,
                    }
                    evaluation.metrics_json = metrics
                    evaluation.error_json = None
                    run.spent_cost_usd += cost.total_usd
                except ProviderError as exc:
                    evaluation.status = "failed"
                    evaluation.error_json = {
                        "code": exc.code,
                        "message": str(exc),
                        "retryable": exc.retryable,
                        "status_code": exc.status_code,
                    }
                    evaluation.metrics_json = {"schema_compliance": 0.0}
                evaluation.completed_at = datetime.now(UTC)
                _aggregate_run(session, run)
                session.commit()
            _aggregate_run(session, run)
            if run.status == "running":
                run.status = "completed" if run.completed_cases == run.total_cases else "completed_with_errors"
            session.commit()
    finally:
        if owns_provider:
            await provider.aclose()


def reset_interrupted_evaluations(session: Session, run: BenchmarkRun) -> None:
    evaluations = session.scalars(select(BenchmarkEvaluation).where(BenchmarkEvaluation.run_id == run.id))
    for evaluation in evaluations:
        if evaluation.status == "running" or (
            evaluation.status == "failed" and (evaluation.error_json or {}).get("retryable")
        ):
            evaluation.status = "pending"
            evaluation.error_json = None
    run.status = "pending"
    run.error_message = None
    run.updated_at = datetime.now(UTC)
    session.commit()


def run_detail(session: Session, run: BenchmarkRun) -> dict[str, Any]:
    evaluations = list(
        session.scalars(
            select(BenchmarkEvaluation)
            .where(BenchmarkEvaluation.run_id == run.id)
            .order_by(BenchmarkEvaluation.request_index)
        )
    )
    return {
        "run": run,
        "progress": {
            "completed": sum(item.status == "completed" for item in evaluations),
            "failed": sum(item.status == "failed" for item in evaluations),
            "pending": sum(item.status == "pending" for item in evaluations),
            "running": sum(item.status == "running" for item in evaluations),
            "total": len(evaluations),
        },
        "evaluations": evaluations,
    }
