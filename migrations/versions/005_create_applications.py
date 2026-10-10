"""Create applications table with a unique Candidate+Job snapshot.

Revision ID: 005
Revises: 004
Create Date: 2026-10-10

"""

from alembic import op
import sqlalchemy as sa

revision = "005"
down_revision = "004"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "applications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("candidate_user_id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("submitted_cv_source", sa.String(length=16), nullable=False),
        sa.Column("submitted_cv_original_filename", sa.String(length=255), nullable=True),
        sa.Column("submitted_cv_content_type", sa.String(length=128), nullable=True),
        sa.Column("submitted_cv_storage_path", sa.String(length=512), nullable=True),
        sa.Column("submitted_cv_text", sa.Text(), nullable=False),
        sa.Column("submitted_cv_updated_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["candidate_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "candidate_user_id", "job_id", name="uq_applications_candidate_job"
        ),
    )
    op.create_index("ix_applications_job_id", "applications", ["job_id"])


def downgrade():
    op.drop_index("ix_applications_job_id", table_name="applications")
    op.drop_table("applications")
