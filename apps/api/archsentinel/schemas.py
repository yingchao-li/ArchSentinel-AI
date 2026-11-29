from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class RepositoryOut(ORMModel):
    id: int
    name: str
    path: str
    default_branch: str
    analyzed_commit: str
    status: str
    is_fixture: bool
    analyzed_at: datetime


class GraphNode(BaseModel):
    id: str
    kind: str
    label: str
    source_path: str | None
    line_start: int | None
    line_end: int | None
    extraction_method: str
    metadata: dict[str, Any]


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    relationship: str
    evidence_path: str
    line_start: int | None
    extraction_method: str


class FindingOut(ORMModel):
    id: str
    rule_id: str
    title: str
    severity: str
    verification: str
    summary: str
    commit_from: str
    commit_to: str
    evidence_json: list[dict[str, Any]]
    affected_nodes: list[str]
    created_at: datetime


class ADROut(ORMModel):
    id: int
    number: str
    title: str
    status: str
    context: str
    problem: str
    alternatives: list[str]
    decision: str
    tradeoffs: str
    consequences: str
    evidence: list[dict[str, Any]]
    validation_approach: str
    ai_generated: bool
    updated_at: datetime


class ADRUpdate(BaseModel):
    title: str = Field(min_length=5, max_length=240)
    status: Literal["draft", "proposed", "accepted", "superseded", "rejected"]
    context: str = Field(min_length=10)
    problem: str = Field(min_length=10)
    alternatives: list[str] = Field(min_length=1)
    decision: str = Field(min_length=10)
    tradeoffs: str = Field(min_length=10)
    consequences: str = Field(min_length=10)
    evidence: list[dict[str, Any]]
    validation_approach: str = Field(min_length=10)


class BenchmarkRunOut(ORMModel):
    id: str
    name: str
    provider: str
    model_id: str
    strategy: str
    status: str
    is_fixture: bool
    completed_cases: int
    total_cases: int
    precision: float | None
    recall: float | None
    f1: float | None
    citation_validity: float | None
    structured_compliance: float | None
    latency_ms: int | None
    tokens: int | None
    estimated_cost_usd: float | None
    results_json: list[dict[str, Any]]
    configuration_json: dict[str, Any]
    budget_usd: float
    max_requests: int
    output_token_limit: int
    spent_cost_usd: float
    error_message: str | None
    executed_at: datetime
    updated_at: datetime


class BenchmarkEvaluationOut(ORMModel):
    id: str
    run_id: str
    case_id: str
    category: str
    model_id: str
    strategy: str
    status: str
    request_index: int
    input_tokens: int | None
    cached_input_tokens: int | None
    output_tokens: int | None
    latency_ms: int | None
    cost_usd: float | None
    cost_kind: str | None
    response_json: dict[str, Any] | None
    metrics_json: dict[str, Any]
    error_json: dict[str, Any] | None
    started_at: datetime | None
    completed_at: datetime | None
