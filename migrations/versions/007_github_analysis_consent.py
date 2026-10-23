"""Add snapshot-scoped GitHub analysis consent.

Revision ID: 007
Revises: 006
Create Date: 2026-10-22

This revision is not applied to the live database by the implementation task.

"""

from alembic import op
import sqlalchemy as sa


revision = "007"
down_revision = "006"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "cvs",
        sa.Column(
            "github_analysis_consent",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        "applications",
        sa.Column(
            "github_analysis_consent",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        "applications",
        sa.Column("github_profile_url", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "ai_evaluations",
        sa.Column(
            "github_analysis_consent",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column(
        "ai_evaluations",
        sa.Column("github_profile_url", sa.String(length=255), nullable=True),
    )


def downgrade():
    op.drop_column("ai_evaluations", "github_profile_url")
    op.drop_column("ai_evaluations", "github_analysis_consent")
    op.drop_column("applications", "github_profile_url")
    op.drop_column("applications", "github_analysis_consent")
    op.drop_column("cvs", "github_analysis_consent")
