"""Drop the obsolete users.role column.

Revision ID: 002
Revises: 001
Create Date: 2026-10-08

Candidate and Recruiter are session modes, not permanent User identity.
"""

from alembic import op
import sqlalchemy as sa

revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_column("users", "role")


def downgrade():
    op.add_column(
        "users",
        sa.Column("role", sa.String(length=32), nullable=False, server_default="candidate"),
    )
    op.alter_column("users", "role", server_default=None)
