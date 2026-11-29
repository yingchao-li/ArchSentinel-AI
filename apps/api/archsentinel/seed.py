from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .config import settings
from .models import ADR, BenchmarkRun, EvidenceEdge, EvidenceNode, Finding, PullRequestReview, Repository
from .services.analyzer import analyze_repository, stable_id
from .services.metrics import citation_validity, classification_metrics
from .services.openapi_diff import compare_openapi

FIXTURE_COMMIT_FROM = "5bf01a2"
FIXTURE_COMMIT_TO = "9ce734d"


def _node_id(kind: str, value: str) -> str:
    return stable_id(kind, value)


def seed_demo(session: Session, *, reset: bool = False) -> Repository:
    existing = session.scalar(select(Repository).where(Repository.name == "ForgeCommerce Fixture"))
    if existing and not reset:
        return existing
    if existing:
        for model in (PullRequestReview, Finding, EvidenceEdge, EvidenceNode):
            session.execute(delete(model).where(model.repository_id == existing.id))
        session.delete(existing)
        session.flush()

    fixture_root = settings.workspace_root / "demo" / "fixtures" / "forgecommerce"
    repository = Repository(
        name="ForgeCommerce Fixture",
        path=str(fixture_root),
        analyzed_commit=FIXTURE_COMMIT_TO,
        default_branch="fixture/architecture-drift",
        status="ready",
        is_fixture=True,
    )
    session.add(repository)
    session.flush()

    files = analyze_repository(fixture_root)
    module_ids: dict[str, str] = {}
    created_module_ids: set[str] = set()
    for file in files:
        top_module = file.module.split(".")[0]
        module_id = module_ids.setdefault(top_module, _node_id("module", top_module))
        if module_id not in created_module_ids:
            session.add(
                EvidenceNode(
                    id=module_id,
                    repository_id=repository.id,
                    kind="module",
                    label=top_module.replace("_", " ").title(),
                    source_path=file.path,
                    extraction_method="language_parser",
                    metadata_json={"module": top_module},
                )
            )
            created_module_ids.add(module_id)
        file_id = _node_id("file", file.path)
        session.add(
            EvidenceNode(
                id=file_id,
                repository_id=repository.id,
                kind="file",
                label=Path(file.path).name,
                source_path=file.path,
                extraction_method="filesystem_scan",
                metadata_json={"module": file.module, "symbols": [s.name for s in file.symbols]},
            )
        )
        session.add(
            EvidenceEdge(
                id=f"contains:{module_id}:{file_id}",
                repository_id=repository.id,
                source_id=module_id,
                target_id=file_id,
                relationship="CONTAINS",
                evidence_path=file.path,
                extraction_method="file_to_module_mapping",
            )
        )
        for symbol in file.symbols:
            symbol_id = _node_id(symbol.kind, f"{file.path}:{symbol.name}")
            session.add(
                EvidenceNode(
                    id=symbol_id,
                    repository_id=repository.id,
                    kind=symbol.kind,
                    label=symbol.name,
                    source_path=file.path,
                    line_start=symbol.line,
                    line_end=symbol.line,
                    extraction_method="python_ast" if file.path.endswith(".py") else "typescript_static_parser",
                    metadata_json={"module": file.module},
                )
            )

    session.flush()
    added_dependencies: set[tuple[str, str]] = set()
    for file in files:
        source_top = file.module.split(".")[0]
        for imported, line in file.imports:
            normalized = imported.lstrip(".").replace("/", ".")
            target_top = normalized.split(".")[0]
            if target_top not in module_ids or target_top == source_top:
                continue
            pair = (source_top, target_top)
            if pair in added_dependencies:
                continue
            added_dependencies.add(pair)
            session.add(
                EvidenceEdge(
                    id=f"imports:{module_ids[source_top]}:{module_ids[target_top]}",
                    repository_id=repository.id,
                    source_id=module_ids[source_top],
                    target_id=module_ids[target_top],
                    relationship="IMPORTS",
                    evidence_path=file.path,
                    line_start=line,
                    extraction_method="python_ast" if file.path.endswith(".py") else "typescript_static_parser",
                )
            )

    api_id = _node_id("api_endpoint", "GET /inventory/{sku}")
    session.add(
        EvidenceNode(
            id=api_id,
            repository_id=repository.id,
            kind="api_endpoint",
            label="GET /inventory/{sku}",
            source_path="openapi/baseline.json",
            extraction_method="openapi_3_parser",
            metadata_json={"removed_in": FIXTURE_COMMIT_TO},
        )
    )
    erp_id = _node_id("external_integration", "ERP Gateway")
    session.add(
        EvidenceNode(
            id=erp_id,
            repository_id=repository.id,
            kind="external_integration",
            label="ERP Gateway",
            source_path="erp/client.py",
            line_start=1,
            extraction_method="configured_boundary",
            metadata_json={"protocol": "HTTP", "fixture": True},
        )
    )
    if "erp" in module_ids:
        session.add(
            EvidenceEdge(
                id=f"depends:{module_ids['erp']}:{erp_id}",
                repository_id=repository.id,
                source_id=module_ids["erp"],
                target_id=erp_id,
                relationship="DEPENDS_ON",
                evidence_path="erp/client.py",
                line_start=1,
                extraction_method="configured_boundary",
            )
        )

    baseline = json.loads((fixture_root / "openapi" / "baseline.json").read_text())
    current = json.loads((fixture_root / "openapi" / "current.json").read_text())
    changes = compare_openapi(baseline, current)
    session.add(
        Finding(
            id="finding-api-breaking-001",
            repository_id=repository.id,
            rule_id="ARCH-API-001",
            title="Backward-incompatible inventory API change",
            severity="critical",
            verification="verified",
            summary=f"OpenAPI comparison found {len(changes)} incompatible changes.",
            commit_from=FIXTURE_COMMIT_FROM,
            commit_to=FIXTURE_COMMIT_TO,
            evidence_json=[
                {"path": "openapi/baseline.json", "category": "openapi_baseline"},
                {"path": "openapi/current.json", "category": "openapi_current"},
                *changes,
            ],
            affected_nodes=[api_id, module_ids.get("inventory", "")],
        )
    )
    drift_evidence = next(
        (
            edge
            for edge in session.new
            if isinstance(edge, EvidenceEdge) and edge.evidence_path == "api/orders.py" and edge.line_start == 2
        ),
        None,
    )
    session.add(
        Finding(
            id="finding-dependency-001",
            repository_id=repository.id,
            rule_id="ARCH-DEP-002",
            title="API bypasses the domain persistence boundary",
            severity="high",
            verification="verified",
            summary="Configured rule forbids api -> persistence imports; static analysis found that edge.",
            commit_from=FIXTURE_COMMIT_FROM,
            commit_to=FIXTURE_COMMIT_TO,
            evidence_json=[
                {
                    "path": "api/orders.py",
                    "line": 2,
                    "extractor": "python_ast",
                    "edge": drift_evidence.id if drift_evidence else None,
                },
                {"rule": "forbid api -> persistence", "source": "demo/scenarios/dependency-rules.json"},
            ],
            affected_nodes=[module_ids["api"], module_ids["persistence"]],
        )
    )
    session.add(
        Finding(
            id="finding-reliability-001",
            repository_id=repository.id,
            rule_id="ARCH-REL-001",
            title="ERP timeout rollback test failed",
            severity="high",
            verification="test_failure",
            summary="An ingested targeted test result shows a reservation is not rolled back after an ERP timeout.",
            commit_from=FIXTURE_COMMIT_FROM,
            commit_to=FIXTURE_COMMIT_TO,
            evidence_json=[
                {"path": "tests/inventory_failure.txt", "category": "ingested_test_result", "status": "failed"}
            ],
            affected_nodes=[module_ids["inventory"], module_ids["erp"]],
        )
    )

    if session.scalar(select(ADR).where(ADR.number == "ADR-001")) is None:
        session.add(
            ADR(
                number="ADR-001",
                title="Protect the order domain from infrastructure adapters",
                status="proposed",
                context="Order creation coordinates pricing, inventory, persistence, and an external ERP boundary.",
                problem="Direct infrastructure imports in API handlers make failure handling and testing inconsistent.",
                alternatives=[
                    "Keep direct adapter imports",
                    "Introduce domain ports",
                    "Move orchestration to the ERP adapter",
                ],
                decision=(
                    "Introduce domain-owned ports and inject persistence and ERP adapters at the application boundary."
                ),
                tradeoffs=(
                    "Adds interfaces and wiring, but isolates volatile infrastructure "
                    "and makes rollback behavior testable."
                ),
                consequences=(
                    "API handlers depend on application services only; adapters implement domain-owned protocols."
                ),
                evidence=[{"path": "api/orders.py", "line": 2, "finding_id": "finding-dependency-001"}],
                validation_approach="Reject forbidden imports in CI and rerun the targeted rollback test.",
                ai_generated=False,
            )
        )

    if session.scalar(select(BenchmarkRun).where(BenchmarkRun.id == "fixture-structured-001")) is None:
        expected = {"removed_endpoint", "new_required_parameter", "removed_response_field"}
        predicted = {change["kind"] for change in changes}
        metrics = classification_metrics(expected, predicted)
        valid_citations = ["openapi/baseline.json", "openapi/current.json"]
        session.add(
            BenchmarkRun(
                id="fixture-structured-001",
                name="Deterministic evaluator smoke run",
                provider="local-deterministic",
                model_id="rules-engine-v1",
                strategy="structured_evidence",
                status="completed",
                is_fixture=True,
                completed_cases=3,
                total_cases=3,
                precision=metrics.precision,
                recall=metrics.recall,
                f1=metrics.f1,
                citation_validity=citation_validity(valid_citations, set(valid_citations)),
                structured_compliance=1.0,
                latency_ms=4,
                tokens=0,
                estimated_cost_usd=0.0,
                results_json=[
                    {"case_id": "api-001", "status": "passed", "source": "deterministic"},
                    {"case_id": "api-002", "status": "passed", "source": "deterministic"},
                    {"case_id": "api-003", "status": "passed", "source": "deterministic"},
                ],
            )
        )

    if session.scalar(select(PullRequestReview).where(PullRequestReview.number == 42)) is None:
        session.add(
            PullRequestReview(
                repository_id=repository.id,
                number=42,
                title="Change inventory contract and order persistence",
                author="fixture-engineer",
                status="changes_requested",
                source="local_fixture",
                changed_files=[
                    {"path": "openapi/current.json", "additions": 5, "deletions": 17},
                    {"path": "api/orders.py", "additions": 3, "deletions": 1},
                    {"path": "inventory/service.py", "additions": 4, "deletions": 2},
                ],
                finding_ids=["finding-api-breaking-001", "finding-dependency-001", "finding-reliability-001"],
                test_results=[
                    {"name": "test_reservation_rolls_back_on_erp_timeout", "status": "failed", "duration_ms": 37}
                ],
                summary=(
                    "Local fixture review: three verified issues require attention before approval. "
                    "No external comment was published."
                ),
            )
        )
    session.commit()
    return repository
