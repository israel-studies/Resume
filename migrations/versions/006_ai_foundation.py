"""Add versioned AI evaluations and pgvector snapshot chunks.

Revision ID: 006
Revises: 005
Create Date: 2026-10-11

"""

from alembic import op
import sqlalchemy as sa

revision = "006"
down_revision = "005"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "applications",
        sa.Column("snapshot_version", sa.Integer(), nullable=False, server_default="1"),
    )
    op.create_table(
        "ai_evaluations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("application_id", sa.Integer(), nullable=False),
        sa.Column("snapshot_version", sa.Integer(), nullable=False),
        sa.Column("snapshot_content_hash", sa.String(length=64), nullable=False),
        sa.Column("snapshot_text", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("score", sa.Float(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("strengths", sa.JSON(), nullable=True),
        sa.Column("gaps", sa.JSON(), nullable=True),
        sa.Column("evidence", sa.JSON(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("processing_started_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "application_id",
            "snapshot_version",
            name="uq_ai_evaluations_application_version",
        ),
    )
    op.create_index(
        "ix_ai_evaluations_application_id", "ai_evaluations", ["application_id"]
    )
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute(
        """
        CREATE TABLE cv_embedding_chunks (
            id SERIAL PRIMARY KEY,
            application_id INTEGER NOT NULL REFERENCES applications(id),
            job_id INTEGER NOT NULL REFERENCES jobs(id),
            snapshot_version INTEGER NOT NULL,
            chunk_index INTEGER NOT NULL,
            chunk_text TEXT NOT NULL,
            content_hash VARCHAR(64) NOT NULL,
            embedding vector NOT NULL,
            created_at TIMESTAMP NOT NULL,
            CONSTRAINT uq_cv_chunks_application_version_index
                UNIQUE (application_id, snapshot_version, chunk_index)
        )
        """
    )


def downgrade():
    op.execute("DROP TABLE IF EXISTS cv_embedding_chunks")
    op.drop_index("ix_ai_evaluations_application_id", table_name="ai_evaluations")
    op.drop_table("ai_evaluations")
    op.drop_column("applications", "snapshot_version")
