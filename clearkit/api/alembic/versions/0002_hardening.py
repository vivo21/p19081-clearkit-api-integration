"""harden submission idempotency

Revision ID: 0002_hardening
Revises: 0001_initial
Create Date: 2026-12-30
"""
from __future__ import annotations

from alembic import op

revision = "0002_hardening"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_index("ix_submission_batches_submission_no", table_name="submission_batches")
    op.create_index(
        "ix_submission_batches_submission_no",
        "submission_batches",
        ["submission_no"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_submission_batches_submission_no", table_name="submission_batches")
    op.create_index(
        "ix_submission_batches_submission_no",
        "submission_batches",
        ["submission_no"],
    )
