# ruff: noqa: E501
from __future__ import annotations

import html
import json
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import BenchmarkEvaluation, BenchmarkRun


def _average(items: list[dict[str, Any]], key: str) -> float | None:
    values = [float(item[key]) for item in items if item.get(key) is not None]
    return sum(values) / len(values) if values else None


def _round(value: float | None) -> float | None:
    return round(value, 6) if value is not None else None


def build_export(session: Session, run_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
    run = session.get(BenchmarkRun, run_id)
    if run is None:
        raise ValueError("Benchmark run not found")
    if run.is_fixture:
        raise ValueError("Fixture runs cannot be published as real benchmark results")
    if run.status not in {"completed", "completed_with_errors"}:
        raise ValueError("Only completed benchmark runs can be exported")
    evaluations = list(
        session.scalars(
            select(BenchmarkEvaluation)
            .where(BenchmarkEvaluation.run_id == run.id)
            .order_by(BenchmarkEvaluation.request_index)
        )
    )
    rows = []
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    categories: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for evaluation in evaluations:
        row = {
            "case_id": evaluation.case_id,
            "category": evaluation.category,
            "model_id": evaluation.model_id,
            "strategy": evaluation.strategy,
            "status": evaluation.status,
            "metrics": evaluation.metrics_json,
            "usage": {
                "input_tokens": evaluation.input_tokens,
                "cached_input_tokens": evaluation.cached_input_tokens,
                "output_tokens": evaluation.output_tokens,
                "latency_ms": evaluation.latency_ms,
                "cost_usd": evaluation.cost_usd,
                "cost_kind": evaluation.cost_kind,
            },
            "output": (evaluation.response_json or {}).get("final"),
            "error": evaluation.error_json,
        }
        rows.append(row)
        if evaluation.status == "completed":
            grouped[(evaluation.model_id, evaluation.strategy)].append(evaluation.metrics_json)
            categories[evaluation.category].append(evaluation.metrics_json)
    comparisons = [
        {
            "model_id": model,
            "strategy": strategy,
            "completed": len(items),
            "precision": _round(_average(items, "precision")),
            "recall": _round(_average(items, "recall")),
            "f1": _round(_average(items, "f1")),
            "citation_validity": _round(_average(items, "citation_validity")),
            "unsupported_claim_rate": _round(_average(items, "unsupported_claim_rate")),
        }
        for (model, strategy), items in sorted(grouped.items())
    ]
    category_results = [
        {
            "category": category,
            "completed": len(items),
            "f1": _round(_average(items, "f1")),
            "citation_validity": _round(_average(items, "citation_validity")),
            "unsupported_claim_rate": _round(_average(items, "unsupported_claim_rate")),
        }
        for category, items in sorted(categories.items())
    ]
    summary = {
        "schema_version": "1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "run_id": run.id,
        "name": run.name,
        "status": run.status,
        "is_fixture": False,
        "provider": run.provider,
        "dataset": run.configuration_json.get("dataset"),
        "configuration": {
            key: run.configuration_json.get(key) for key in ("case_ids", "model_ids", "strategies")
        },
        "completed_evaluations": run.completed_cases,
        "total_evaluations": run.total_cases,
        "budget_usd": run.budget_usd,
        "recorded_cost_usd": _round(run.spent_cost_usd),
        "cost_label": "Calculated from provider-reported token usage and the versioned pricing catalog.",
        "comparisons": comparisons,
        "categories": category_results,
        "methodology": [
            "Both strategies use the same selected scenarios and scoring rubrics from the 15-scenario benchmark dataset.",
            "Reference answers are loaded only by the local deterministic grader after model execution.",
            "Evidence citations are checked against files and line ranges in the analyzed synthetic repository.",
            "Only final structured model answers are persisted; private reasoning traces are neither requested nor stored.",
        ],
        "limitations": [
            "The benchmark uses a synthetic repository and a small curated dataset.",
            "Finding labels are graded deterministically; subjective architecture advice is flagged for human review.",
            "Provider behavior, routing, and pricing can change after the recorded execution date.",
            "A single run does not establish statistical significance; repeat runs are recommended.",
        ],
    }
    results = {"summary": summary, "evaluations": rows}
    return results, summary


def _percent(value: float | None) -> str:
    return "N/A" if value is None else f"{value * 100:.1f}%"


def render_html(summary: dict[str, Any], results: dict[str, Any]) -> str:
    cards = "".join(
        f"""
        <article class="card">
          <div class="meta">{html.escape(item['model_id'])} · {html.escape(item['strategy'].replace('_', ' '))}</div>
          <h3>F1 {_percent(item['f1'])}</h3>
          <div class="bar"><span style="width:{(item['f1'] or 0) * 100:.2f}%"></span></div>
          <dl><div><dt>Precision</dt><dd>{_percent(item['precision'])}</dd></div><div><dt>Recall</dt><dd>{_percent(item['recall'])}</dd></div><div><dt>Citation validity</dt><dd>{_percent(item['citation_validity'])}</dd></div><div><dt>Unsupported claims</dt><dd>{_percent(item['unsupported_claim_rate'])}</dd></div></dl>
        </article>"""
        for item in summary["comparisons"]
    )
    category_rows = "".join(
        f"<tr><td>{html.escape(item['category'])}</td><td>{item['completed']}</td><td>{_percent(item['f1'])}</td><td>{_percent(item['citation_validity'])}</td><td>{_percent(item['unsupported_claim_rate'])}</td></tr>"
        for item in summary["categories"]
    )
    limitations = "".join(f"<li>{html.escape(item)}</li>" for item in summary["limitations"])
    methodology = "".join(f"<li>{html.escape(item)}</li>" for item in summary["methodology"])
    failures = [item for item in results["evaluations"] if item["status"] != "completed"]
    failure_rows = "".join(
        f"<tr><td>{html.escape(item['case_id'])}</td><td>{html.escape(item['model_id'])}</td><td>{html.escape(item['strategy'])}</td><td>{html.escape(str((item.get('error') or {}).get('code', item['status'])))}</td></tr>"
        for item in failures
    ) or '<tr><td colspan="4">No failed evaluations.</td></tr>'
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ArchSentinel DeepSeek Benchmark Report</title><style>
:root{{--ink:#0b1220;--muted:#5f6b7c;--line:#dfe5ed;--soft:#f3f6fa;--blue:#2457e6;--green:#0f9f6e}}*{{box-sizing:border-box}}body{{margin:0;color:var(--ink);background:#fff;font:16px/1.6 Inter,ui-sans-serif,system-ui,sans-serif}}main{{width:min(1120px,calc(100% - 32px));margin:auto;padding:64px 0}}.eyebrow{{font-size:12px;font-weight:800;letter-spacing:.14em;text-transform:uppercase;color:var(--blue)}}h1{{max-width:820px;font-size:clamp(2.6rem,6vw,5.4rem);line-height:1;letter-spacing:-.055em;margin:12px 0 24px}}.lead{{max-width:780px;color:var(--muted);font-size:19px}}.facts,.cards{{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin:42px 0}}.fact,.card{{padding:24px;border:1px solid var(--line);border-radius:18px;background:#fff}}.fact strong{{display:block;font-size:28px}}.fact span,.meta{{color:var(--muted);font-size:12px}}.cards{{grid-template-columns:repeat(2,1fr)}}.card h3{{font-size:28px;margin:10px 0}}.bar{{height:10px;border-radius:20px;background:var(--soft);overflow:hidden}}.bar span{{height:100%;display:block;background:var(--blue)}}dl div{{display:flex;justify-content:space-between;border-top:1px solid var(--line);padding:10px 0}}dt{{color:var(--muted)}}dd{{margin:0;font-weight:700}}section{{margin:72px 0}}h2{{font-size:38px;letter-spacing:-.04em}}table{{width:100%;border-collapse:collapse}}th,td{{padding:13px;border-bottom:1px solid var(--line);text-align:left}}th{{color:var(--muted);font-size:12px;text-transform:uppercase}}.note{{padding:24px;border:1px solid #bee8d8;border-radius:16px;background:#effaf6}}code{{font-size:12px}}@media(max-width:760px){{.facts,.cards{{grid-template-columns:1fr 1fr}}table{{display:block;overflow:auto}}}}@media(max-width:480px){{.facts,.cards{{grid-template-columns:1fr}}}}
</style></head><body><main><div class="eyebrow">ArchSentinel AI · recorded experiment</div><h1>Does architecture evidence improve DeepSeek?</h1><p class="lead">A reproducible comparison of direct prompting and evidence-grounded analysis across the ArchSentinel architecture benchmark. All values below come from persisted execution records.</p>
<div class="facts"><div class="fact"><strong>{summary['completed_evaluations']}/{summary['total_evaluations']}</strong><span>completed evaluations</span></div><div class="fact"><strong>${summary['recorded_cost_usd'] or 0:.4f}</strong><span>recorded API cost</span></div><div class="fact"><strong>{len(summary['configuration']['case_ids'] or [])}</strong><span>benchmark scenarios</span></div><div class="fact"><strong>{len(summary['comparisons'])}</strong><span>model / strategy profiles</span></div></div>
<section><h2>Comparison</h2><div class="cards">{cards}</div></section>
<section><h2>Per-category results</h2><table><thead><tr><th>Category</th><th>Completed</th><th>F1</th><th>Citation validity</th><th>Unsupported claims</th></tr></thead><tbody>{category_rows}</tbody></table></section>
<section><h2>Failed-case analysis</h2><table><thead><tr><th>Case</th><th>Model</th><th>Strategy</th><th>Status</th></tr></thead><tbody>{failure_rows}</tbody></table></section>
<section class="note"><h2>Methodology</h2><ul>{methodology}</ul><p><strong>Cost basis:</strong> {html.escape(summary['cost_label'])}</p><p><strong>Run ID:</strong> <code>{html.escape(summary['run_id'])}</code></p></section>
<section><h2>Limitations</h2><ul>{limitations}</ul></section></main></body></html>"""


def export_run(session: Session, run_id: str, output_directory: Path) -> list[Path]:
    results, summary = build_export(session, run_id)
    output_directory.mkdir(parents=True, exist_ok=True)
    results_path = output_directory / "benchmark-results.json"
    summary_path = output_directory / "benchmark-summary.json"
    report_path = output_directory / "benchmark-report.html"
    results_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    report_path.write_text(render_html(summary, results), encoding="utf-8")
    return [results_path, summary_path, report_path]
