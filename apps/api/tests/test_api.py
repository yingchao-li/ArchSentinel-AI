from fastapi.testclient import TestClient

from archsentinel.main import app


def test_demo_vertical_slice() -> None:
    with TestClient(app) as client:
        assert client.get("/api/v1/health").json()["status"] == "ok"
        repositories = client.get("/api/v1/repositories").json()
        fixture = next(item for item in repositories if item["is_fixture"])
        overview = client.get("/api/v1/overview").json()
        assert overview["kpis"]["repositories"] >= 1
        assert overview["kpis"]["violations"] == 3
        graph = client.get(f"/api/v1/repositories/{fixture['id']}/graph").json()
        assert any(node["kind"] == "module" for node in graph["nodes"])
        assert any(edge["relationship"] == "IMPORTS" for edge in graph["edges"])
        changes = client.get(f"/api/v1/repositories/{fixture['id']}/changes").json()
        assert len(changes["findings"]) == 3
        assert changes["ai_suggestions"] == []


def test_benchmark_preflight_is_local_and_paid_run_requires_backend_key() -> None:
    with TestClient(app) as client:
        config = client.get("/api/v1/benchmarks/config").json()
        assert config["configured"] is False
        plan = {
            "model_ids": ["deepseek-flash", "deepseek-v4-pro"],
            "strategies": ["direct", "evidence_grounded"],
            "case_ids": ["api-001", "api-002"],
            "budget_usd": 2,
            "max_requests": 60,
            "output_token_limit": 1200,
        }
        preflight = client.post("/api/v1/benchmarks/preflight", json=plan)
        assert preflight.status_code == 200
        assert preflight.json()["request_count"] == 8
        paid = client.post(
            "/api/v1/benchmarks/runs",
            json={**plan, "name": "must not start", "confirmation": "RUN_PAID_DEEPSEEK_BENCHMARK"},
        )
        assert paid.status_code == 409
