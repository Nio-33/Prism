"""initial schema: domains, scans, check_results

Revision ID: 0001
Revises:
Create Date: 2026-05-08

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "domains",
        sa.Column("domain", sa.String(length=253), primary_key=True),
        sa.Column("first_scanned_at", sa.DateTime(timezone=True)),
        sa.Column("last_scanned_at", sa.DateTime(timezone=True)),
        sa.Column("latest_scan_id", postgresql.UUID(as_uuid=True)),
        sa.Column("latest_score", sa.Integer()),
        sa.Column("latest_grade", sa.String(length=4)),
        sa.Column("latest_category_scores", postgresql.JSONB()),
    )

    op.create_table(
        "scans",
        sa.Column("scan_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "domain",
            sa.String(length=253),
            sa.ForeignKey("domains.domain"),
            nullable=False,
        ),
        sa.Column("triggered_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("trigger_source", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("overall_score", sa.Integer()),
        sa.Column("grade", sa.String(length=4)),
        sa.Column("category_scores", postgresql.JSONB()),
        sa.Column("source_ip", postgresql.INET()),
    )
    op.create_index(
        "ix_scans_domain_triggered_at",
        "scans",
        ["domain", sa.text("triggered_at DESC")],
    )

    op.create_table(
        "check_results",
        sa.Column("check_result_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "scan_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("scans.scan_id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "seq",
            sa.BigInteger(),
            sa.Identity(always=False),
            nullable=False,
            unique=True,
        ),
        sa.Column("check_id", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("score", sa.Integer()),
        sa.Column("severity", sa.String(length=16)),
        sa.Column("observed_value", sa.Text()),
        sa.Column("expected_value", sa.Text()),
        sa.Column("raw_data", postgresql.JSONB()),
        sa.Column("remediation_id", sa.String(length=128)),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_check_results_scan_id", "check_results", ["scan_id"])
    op.create_index("ix_check_results_scan_id_seq", "check_results", ["scan_id", "seq"])


def downgrade() -> None:
    op.drop_index("ix_check_results_scan_id_seq", table_name="check_results")
    op.drop_index("ix_check_results_scan_id", table_name="check_results")
    op.drop_table("check_results")
    op.drop_index("ix_scans_domain_triggered_at", table_name="scans")
    op.drop_table("scans")
    op.drop_table("domains")
