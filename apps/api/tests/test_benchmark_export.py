import json

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from archsentinel.database import Base
from archsentinel.models import BenchmarkEvaluation, BenchmarkRun
from archsentinel.services.benchmark_export import export_run


def test_export_integrity_and_fixture_guard(tmp_path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'export.db'}")
    Base.metadata.create_all(engine)
    maker = sessionmaker(bind=engine, expire_on_commit=False)
    with maker() as session:
        fixture = BenchmarkRun(
            id="fixture",
            name="fixture",
            provider="local",
            model_id="rules",
            strategy="direct",
            status="completed",
            is_fixture=True,
            completed_cases=1,
            total_cases=1,
        )
        session.add(fixture)
        real = BenchmarkRun(
            id="real",
            name="real",
            provider="deepseek",
            model_id="deepseek-flash",
            strategy="direct,evidence_grounded",
            status="completed",
            is_fixture=False,
            completed_cases=1,
            total_cases=1,
            configuration_json={
                "dataset": "architecture-v1",
                "case_ids": ["api-001"],
                "model_ids": ["deepseek-flash"],
                "strategies": ["direct"],
            },
            spent_cost_usd=0.001,
        )
        session.add(real)
        session.add(
            BenchmarkEvaluation(
                id="real:api-001:flash:direct",
                run_id="real",
                case_id="api-001",
                category="API Compatibility",
                model_id="deepseek-flash",
                strategy="direct",
                status="completed",
                request_index=1,
                input_tokens=100,
                output_tokens=50,
                latency_ms=100,
                cost_usd=0.001,
                cost_kind="calculated_from_provider_usage",
                response_json={"final": {"findings": []}},
                metrics_json={
                    "precision": 1.0,
                    "recall": 1.0,
                    "f1": 1.0,
                    "citation_validity": 1.0,
                    "unsupported_claim_rate": 0.0,
                },
            )
        )
        session.commit()
        with pytest.raises(ValueError, match="Fixture"):
            export_run(session, "fixture", tmp_path / "fixture-output")
        paths = export_run(session, "real", tmp_path / "real-output")
    assert {path.name for path in paths} == {
        "benchmark-results.json",
        "benchmark-summary.json",
        "benchmark-report.html",
    }
    summary = json.loads((tmp_path / "real-output" / "benchmark-summary.json").read_text())
    assert summary["is_fixture"] is False
    assert summary["comparisons"][0]["f1"] == 1.0
    report = (tmp_path / "real-output" / "benchmark-report.html").read_text()
    assert "Does architecture evidence improve DeepSeek?" in report
