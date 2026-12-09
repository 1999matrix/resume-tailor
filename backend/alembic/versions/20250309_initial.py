"""initial schema

Revision ID: 20250309_initial
Revises:
Create Date: 2025-03-09
"""

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

from app.db.base import Base
from app.models import entities  # noqa: F401

revision = "20250309_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS ix_skills_user_lower_name ON skills (user_id, lower(name))"
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_resume_templates_system_slug "
        "ON resume_templates (slug) WHERE user_id IS NULL"
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_resume_templates_user_slug "
        "ON resume_templates (user_id, slug) WHERE user_id IS NOT NULL"
    )


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
    op.execute("DROP EXTENSION IF EXISTS vector")