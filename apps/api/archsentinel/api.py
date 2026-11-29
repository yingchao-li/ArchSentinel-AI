from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Any, Literal

import networkx as nx
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .config import settings
from .database import get_session
from .models import (
    ADR,
    BenchmarkEvaluation,
    BenchmarkRun,
    EvidenceEdge,
    EvidenceNode,
    Finding,
    PullRequestReview,
    Repository,
)
from .schemas import (
    ADROut,
    ADRUpdate,
    BenchmarkEvaluationOut,
    BenchmarkRunOut,
    FindingOut,
    GraphEdge,
    GraphNode,
    RepositoryOut,
)
from .seed import seed_demo
from .services.analyzer import analyze_repository
from .services.benchmark_export import build_export, render_html
from .services.benchmarking import create_run, execute_run, load_dataset, preflight, reset_interrupted_evaluations
from .services.pricing import PricingCatalog

router = APIRouter(prefix="/api/v1")
SessionDep = Annotated[Session, Depends(get_session)]
_benchmark_tasks: set[asyncio.Task[None]] = set()


class AnalyzeRequest(BaseModel):
    path: str = Field(min_length=1)
    name: str = Field(min_length=2, max_length=160)


class BenchmarkPlanRequest(BaseModel):
    model_ids: list[str] = Field(min_length=1, max_length=2)
    strategies: list[Literal["direct", "evidence_grounded"]] = Field(min_length=1, max_length=2)
    case_ids: list[str] = Field(min_length=1, max_length=15)
    budget_usd: float = Field(default=2.0, gt=0, le=100)
    max_requests: int = Field(default=60, ge=1, le=60)
    output_token_limit: int = Field(default=1200, ge=256, le=8192)


class BenchmarkStartRequest(BenchmarkPlanRequest):
    name: str = Field(default="DeepSeek architecture evidence comparison", min_length=3, max_length=160)
    confirmation: Literal["RUN_PAID_DEEPSEEK_BENCHMARK"]


def _retain_task(task: asyncio.Task[None]) -> None:
    _benchmark_tasks.add(task)

    def done(completed: asyncio.Task[None]) -> None:
        _benchmark_tasks.discard(completed)
        try:
            completed.exception()
        except (asyncio.CancelledError, Exception):
            pass

    task.add_done_callback(done)


def _repository(session: Session, repository_id: int) -> Repository:
    repository = session.get(Repository, repository_id)
    if repository is None:
        raise HTTPException(404, "Repository not found")
    return repository


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "archsentinel-api"}


@router.post("/demo/reset", response_model=RepositoryOut)
def reset_demo(session: SessionDep) -> Repository:
    return seed_demo(session, reset=True)


@router.get("/repositories", response_model=list[RepositoryOut])
def repositories(session: SessionDep) -> list[Repository]:
    return list(session.scalars(select(Repository).order_by(Repository.analyzed_at.desc())))


@router.post("/repositories/analyze", response_model=RepositoryOut)
def analyze(request: AnalyzeRequest, session: SessionDep) -> Repository:
    requested = Path(request.path).expanduser().resolve(strict=True)
    workspace = settings.workspace_root.resolve(strict=True)
    if not requested.is_dir() or not requested.is_relative_to(workspace):
        raise HTTPException(400, "Only directories inside the configured workspace may be analyzed")
    files = analyze_repository(requested, settings.max_repository_files)
    repository = Repository(
        name=request.name,
        path=str(requested),
        analyzed_commit="working-tree",
        status="ready",
        is_fixture=False,
    )
    session.add(repository)
    session.flush()
    for item in files:
        session.add(
            EvidenceNode(
                id=f"repo-{repository.id}:file:{item.path}",
                repository_id=repository.id,
                kind="file",
                label=Path(item.path).name,
                source_path=item.path,
                extraction_method="static_parser",
                metadata_json={"module": item.module, "symbols": [symbol.name for symbol in item.symbols]},
            )
        )
    session.commit()
    return repository


@router.get("/overview")
def overview(session: SessionDep) -> dict[str, Any]:
    repositories_count = session.scalar(select(func.count()).select_from(Repository)) or 0
    modules_count = (
        session.scalar(select(func.count()).select_from(EvidenceNode).where(EvidenceNode.kind == "module")) or 0
    )
    violations_count = session.scalar(select(func.count()).select_from(Finding)) or 0
    runs_count = session.scalar(select(func.count()).select_from(BenchmarkRun)) or 0
    adrs_count = session.scalar(select(func.count()).select_from(ADR)) or 0
    reviews_count = session.scalar(select(func.count()).select_from(PullRequestReview)) or 0
    findings = list(session.scalars(select(Finding).order_by(Finding.created_at.desc()).limit(5)))
    return {
        "kpis": {
            "repositories": repositories_count,
            "analyzed_commits": repositories_count,
            "components": modules_count,
            "violations": violations_count,
            "benchmark_runs": runs_count,
            "adrs": adrs_count,
            "reviews": reviews_count,
        },
        "recent_activity": [
            {
                "id": finding.id,
                "title": finding.title,
                "type": "verified_finding",
                "severity": finding.severity,
                "timestamp": finding.created_at.isoformat(),
            }
            for finding in findings
        ],
        "methodology": (
            "Counts are calculated from persisted application records; the bundled repository "
            "and run are labeled fixtures."
        ),
    }


@router.get("/repositories/{repository_id}/graph")
def graph(
    repository_id: int,
    session: SessionDep,
    kind: Annotated[list[str] | None, Query()] = None,
) -> dict[str, Any]:
    _repository(session, repository_id)
    nodes = list(session.scalars(select(EvidenceNode).where(EvidenceNode.repository_id == repository_id)))
    if kind:
        nodes = [node for node in nodes if node.kind in kind]
    node_ids = {node.id for node in nodes}
    edges = [
        edge
        for edge in session.scalars(select(EvidenceEdge).where(EvidenceEdge.repository_id == repository_id))
        if edge.source_id in node_ids and edge.target_id in node_ids
    ]
    return {
        "nodes": [
            GraphNode(
                id=node.id,
                kind=node.kind,
                label=node.label,
                source_path=node.source_path,
                line_start=node.line_start,
                line_end=node.line_end,
                extraction_method=node.extraction_method,
                metadata=node.metadata_json,
            )
            for node in nodes
        ],
        "edges": [
            GraphEdge(
                id=edge.id,
                source=edge.source_id,
                target=edge.target_id,
                relationship=edge.relationship,
                evidence_path=edge.evidence_path,
                line_start=edge.line_start,
                extraction_method=edge.extraction_method,
            )
            for edge in edges
        ],
    }


@router.get("/repositories/{repository_id}/impact/{node_id:path}")
def impact(repository_id: int, node_id: str, session: SessionDep) -> dict[str, Any]:
    _repository(session, repository_id)
    nodes = list(session.scalars(select(EvidenceNode).where(EvidenceNode.repository_id == repository_id)))
    edges = list(session.scalars(select(EvidenceEdge).where(EvidenceEdge.repository_id == repository_id)))
    if node_id not in {node.id for node in nodes}:
        raise HTTPException(404, "Graph node not found")
    graph = nx.DiGraph((edge.source_id, edge.target_id) for edge in edges)
    return {
        "node_id": node_id,
        "upstream": sorted(nx.ancestors(graph, node_id)),
        "downstream": sorted(nx.descendants(graph, node_id)),
    }


@router.get("/repositories/{repository_id}/source")
def source(repository_id: int, path: str, session: SessionDep) -> dict[str, str]:
    repository = _repository(session, repository_id)
    root = Path(repository.path).resolve(strict=True)
    requested = (root / path).resolve(strict=True)
    if not requested.is_file() or not requested.is_relative_to(root) or requested.is_symlink():
        raise HTTPException(400, "Unsafe source path")
    if requested.stat().st_size > 250_000:
        raise HTTPException(413, "Source evidence exceeds display limit")
    return {"path": path, "content": requested.read_text(encoding="utf-8", errors="replace")}


@router.get("/repositories/{repository_id}/changes")
def changes(repository_id: int, session: SessionDep) -> dict[str, Any]:
    repository = _repository(session, repository_id)
    findings = list(session.scalars(select(Finding).where(Finding.repository_id == repository_id)))
    return {
        "repository": repository.name,
        "from_commit": "5bf01a2",
        "to_commit": repository.analyzed_commit,
        "modified_files": [
            {"path": "openapi/current.json", "status": "modified", "module": "inventory"},
            {"path": "api/orders.py", "status": "modified", "module": "api"},
            {"path": "inventory/service.py", "status": "modified", "module": "inventory"},
        ],
        "added_dependencies": [{"source": "api", "target": "persistence", "evidence": "api/orders.py:2"}],
        "removed_dependencies": [],
        "findings": [FindingOut.model_validate(finding) for finding in findings],
        "ai_suggestions": [],
        "notice": "AI suggestions are empty until a user explicitly runs an enabled provider.",
    }


@router.get("/findings", response_model=list[FindingOut])
def findings(session: SessionDep) -> list[Finding]:
    return list(session.scalars(select(Finding).order_by(Finding.created_at.desc())))


@router.get("/benchmarks/runs", response_model=list[BenchmarkRunOut])
def benchmark_runs(session: SessionDep) -> list[BenchmarkRun]:
    return list(session.scalars(select(BenchmarkRun).order_by(BenchmarkRun.executed_at.desc())))


@router.get("/benchmarks/config")
def benchmark_config() -> dict[str, Any]:
    pricing = PricingCatalog.load(settings.resolved_pricing_file)
    dataset = load_dataset()
    return {
        "provider": "deepseek",
        "configured": settings.deepseek_api_key is not None,
        "base_url": settings.deepseek_base_url,
        "models": [
            {"id": model_id, "display_name": details.display_name}
            for model_id, details in pricing.models.items()
        ],
        "strategies": ["direct", "evidence_grounded"],
        "dataset": {
            "name": dataset["name"],
            "version": dataset["version"],
            "cases": [
                {"id": case["id"], "category": case["category"], "difficulty": case["difficulty"]}
                for case in dataset["cases"]
            ],
        },
        "defaults": {
            "budget_usd": settings.benchmark_default_budget_usd,
            "max_requests": settings.benchmark_default_max_requests,
            "output_token_limit": settings.benchmark_default_output_tokens,
            "smoke_case_ids": [case["id"] for case in dataset["cases"][:2]],
        },
        "pricing": {
            "currency": pricing.currency,
            "effective_date": pricing.effective_date,
            "retrieved_date": pricing.retrieved_date,
            "source": pricing.source,
        },
        "notice": "No paid request is made until a confirmed experiment is submitted.",
    }


@router.post("/benchmarks/preflight")
def benchmark_preflight(body: BenchmarkPlanRequest) -> dict[str, Any]:
    pricing = PricingCatalog.load(settings.resolved_pricing_file)
    try:
        plan = preflight(
            model_ids=body.model_ids,
            strategies=body.strategies,
            case_ids=body.case_ids,
            max_output_tokens=body.output_token_limit,
            pricing=pricing,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    plan["budget_usd"] = body.budget_usd
    plan["within_budget"] = plan["maximum_estimated_cost_usd"] <= body.budget_usd
    plan["within_request_limit"] = plan["request_count"] <= body.max_requests
    plan["provider_configured"] = settings.deepseek_api_key is not None
    return plan


@router.post("/benchmarks/runs", response_model=BenchmarkRunOut, status_code=202)
async def start_benchmark(body: BenchmarkStartRequest, session: SessionDep) -> BenchmarkRun:
    if settings.deepseek_api_key is None:
        raise HTTPException(409, "DEEPSEEK_API_KEY is not configured on the backend")
    pricing = PricingCatalog.load(settings.resolved_pricing_file)
    try:
        run = create_run(
            session,
            name=body.name,
            model_ids=body.model_ids,
            strategies=body.strategies,
            case_ids=body.case_ids,
            budget_usd=body.budget_usd,
            max_requests=body.max_requests,
            output_token_limit=body.output_token_limit,
            pricing=pricing,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    _retain_task(asyncio.create_task(execute_run(run.id)))
    return run


@router.get("/benchmarks/runs/{run_id}")
def benchmark_run_detail(run_id: str, session: SessionDep) -> dict[str, Any]:
    run = session.get(BenchmarkRun, run_id)
    if run is None:
        raise HTTPException(404, "Benchmark run not found")
    evaluations = list(
        session.scalars(
            select(BenchmarkEvaluation)
            .where(BenchmarkEvaluation.run_id == run_id)
            .order_by(BenchmarkEvaluation.request_index)
        )
    )
    return {
        "run": BenchmarkRunOut.model_validate(run),
        "progress": {
            "completed": sum(item.status == "completed" for item in evaluations),
            "failed": sum(item.status == "failed" for item in evaluations),
            "pending": sum(item.status == "pending" for item in evaluations),
            "running": sum(item.status == "running" for item in evaluations),
            "total": len(evaluations),
        },
        "evaluations": [BenchmarkEvaluationOut.model_validate(item) for item in evaluations],
    }


@router.post("/benchmarks/runs/{run_id}/resume", response_model=BenchmarkRunOut, status_code=202)
async def resume_benchmark(
    run_id: str,
    confirmation: Literal["RUN_PAID_DEEPSEEK_BENCHMARK"],
    session: SessionDep,
) -> BenchmarkRun:
    if settings.deepseek_api_key is None:
        raise HTTPException(409, "DEEPSEEK_API_KEY is not configured on the backend")
    run = session.get(BenchmarkRun, run_id)
    if run is None:
        raise HTTPException(404, "Benchmark run not found")
    if run.is_fixture:
        raise HTTPException(400, "Fixture runs cannot be resumed")
    reset_interrupted_evaluations(session, run)
    _retain_task(asyncio.create_task(execute_run(run.id)))
    return run


@router.get("/benchmarks/runs/{run_id}/export/results.json")
def export_benchmark_results(run_id: str, session: SessionDep) -> dict[str, Any]:
    try:
        results, _ = build_export(session, run_id)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return results


@router.get("/benchmarks/runs/{run_id}/export/summary.json")
def export_benchmark_summary(run_id: str, session: SessionDep) -> dict[str, Any]:
    try:
        _, summary = build_export(session, run_id)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return summary


@router.get("/benchmarks/runs/{run_id}/export/report.html")
def export_benchmark_report(run_id: str, session: SessionDep) -> Response:
    try:
        results, summary = build_export(session, run_id)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return Response(
        render_html(summary, results),
        media_type="text/html",
        headers={"Content-Disposition": f"attachment; filename=archsentinel-benchmark-{run_id}.html"},
    )


@router.get("/benchmarks/dataset")
def benchmark_dataset() -> dict[str, Any]:
    path = settings.workspace_root / "benchmarks" / "datasets" / "architecture-v1.json"
    data = json.loads(path.read_text())
    return {
        "name": data["name"],
        "version": data["version"],
        "case_count": len(data["cases"]),
        "categories": sorted({case["category"] for case in data["cases"]}),
    }


@router.get("/adrs", response_model=list[ADROut])
def adrs(session: SessionDep) -> list[ADR]:
    return list(session.scalars(select(ADR).order_by(ADR.number)))


@router.put("/adrs/{adr_id}", response_model=ADROut)
def update_adr(adr_id: int, body: ADRUpdate, session: SessionDep) -> ADR:
    adr = session.get(ADR, adr_id)
    if adr is None:
        raise HTTPException(404, "ADR not found")
    for key, value in body.model_dump().items():
        setattr(adr, key, value)
    adr.updated_at = datetime.now(UTC)
    session.commit()
    return adr


@router.get("/reviews")
def reviews(session: SessionDep) -> list[dict[str, Any]]:
    records = list(session.scalars(select(PullRequestReview).order_by(PullRequestReview.created_at.desc())))
    return [
        {
            "id": item.id,
            "number": item.number,
            "title": item.title,
            "author": item.author,
            "status": item.status,
            "source": item.source,
            "changed_files": item.changed_files,
            "finding_ids": item.finding_ids,
            "test_results": item.test_results,
            "summary": item.summary,
            "created_at": item.created_at,
            "publication_status": "not_published",
        }
        for item in records
    ]


def _report_payload(session: Session) -> dict[str, Any]:
    repository = session.scalar(select(Repository).order_by(Repository.id))
    findings = list(session.scalars(select(Finding).order_by(Finding.severity)))
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "methodology": (
            "Static parsing, OpenAPI structural comparison, configured dependency rules, and ingested test evidence."
        ),
        "repository": RepositoryOut.model_validate(repository).model_dump(mode="json") if repository else None,
        "findings": [FindingOut.model_validate(item).model_dump(mode="json") for item in findings],
        "limitations": ["Fixture findings are illustrative but reproducible.", "No remote AI provider was called."],
    }


@router.get("/reports/architecture.json")
def report_json(session: SessionDep) -> dict[str, Any]:
    return _report_payload(session)


@router.get("/reports/architecture.md")
def report_markdown(session: SessionDep) -> Response:
    data = _report_payload(session)
    repository = data["repository"] or {}
    lines = [
        "# ArchSentinel Architecture Change Report",
        "",
        f"Generated: {data['generated_at']}",
        f"Repository: {repository.get('name', 'None')}",
        f"Analyzed commit: {repository.get('analyzed_commit', 'N/A')}",
        "",
        "## Methodology",
        "",
        data["methodology"],
        "",
        "## Verified findings",
        "",
    ]
    for finding in data["findings"]:
        lines.extend(
            [
                f"### {finding['title']}",
                "",
                f"- Rule: `{finding['rule_id']}`",
                f"- Verification: `{finding['verification']}`",
                f"- Evidence: `{finding['evidence_json']}`",
                "",
            ]
        )
    return Response(
        "\n".join(lines),
        media_type="text/markdown",
        headers={"Content-Disposition": "attachment; filename=archsentinel-report.md"},
    )
