"""real benchmark execution records

Revision ID: a82d7fc71d09
Revises: 54b02abff16f
Create Date: 2026-11-29
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a82d7fc71d09"
down_revision: str | None = "54b02abff16f"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    existing_columns = {column["name"] for column in inspector.get_columns("benchmark_runs")}
    additions = [
        sa.Column("configuration_json", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("budget_usd", sa.Float(), nullable=False, server_default="2.0"),
        sa.Column("max_requests", sa.Integer(), nullable=False, server_default="60"),
        sa.Column("output_token_limit", sa.Integer(), nullable=False, server_default="1200"),
        sa.Column("spent_cost_usd", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    ]
    for column in additions:
        if column.name not in existing_columns:
            op.add_column("benchmark_runs", column)
    op.execute("UPDATE benchmark_runs SET updated_at = executed_at WHERE updated_at IS NULL")

    if "benchmark_evaluations" not in inspector.get_table_names():
        op.create_table(
            "benchmark_evaluations",
            sa.Column("id", sa.String(length=140), nullable=False),
            sa.Column("run_id", sa.String(length=80), nullable=False),
            sa.Column("case_id", sa.String(length=80), nullable=False),
            sa.Column("category", sa.String(length=120), nullable=False),
            sa.Column("model_id", sa.String(length=160), nullable=False),
            sa.Column("strategy", sa.String(length=80), nullable=False),
            sa.Column("status", sa.String(length=32), nullable=False),
            sa.Column("request_index", sa.Integer(), nullable=False),
            sa.Column("input_tokens", sa.Integer(), nullable=True),
            sa.Column("cached_input_tokens", sa.Integer(), nullable=True),
            sa.Column("output_tokens", sa.Integer(), nullable=True),
            sa.Column("latency_ms", sa.Integer(), nullable=True),
            sa.Column("cost_usd", sa.Float(), nullable=True),
            sa.Column("cost_kind", sa.String(length=64), nullable=True),
            sa.Column("response_json", sa.JSON(), nullable=True),
            sa.Column("metrics_json", sa.JSON(), nullable=False),
            sa.Column("error_json", sa.JSON(), nullable=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.ForeignKeyConstraint(["run_id"], ["benchmark_runs.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_benchmark_evaluations_run_id", "benchmark_evaluations", ["run_id"])
        op.create_index("ix_benchmark_evaluations_case_id", "benchmark_evaluations", ["case_id"])
        op.create_index("ix_benchmark_evaluations_category", "benchmark_evaluations", ["category"])
        op.create_index("ix_benchmark_evaluations_model_id", "benchmark_evaluations", ["model_id"])
        op.create_index("ix_benchmark_evaluations_strategy", "benchmark_evaluations", ["strategy"])
        op.create_index("ix_benchmark_evaluations_status", "benchmark_evaluations", ["status"])


def downgrade() -> None:
    for name in (
        "ix_benchmark_evaluations_status",
        "ix_benchmark_evaluations_strategy",
        "ix_benchmark_evaluations_model_id",
        "ix_benchmark_evaluations_category",
        "ix_benchmark_evaluations_case_id",
        "ix_benchmark_evaluations_run_id",
    ):
        op.drop_index(name, table_name="benchmark_evaluations")
    op.drop_table("benchmark_evaluations")
    for column in (
        "updated_at",
        "error_message",
        "spent_cost_usd",
        "output_token_limit",
        "max_requests",
        "budget_usd",
        "configuration_json",
    ):
        op.drop_column("benchmark_runs", column)
