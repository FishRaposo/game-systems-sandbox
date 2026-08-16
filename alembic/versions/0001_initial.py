"""initial schema — simulation_runs

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-15

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import context, op

# revision identifiers, used by Alembic.
revision: str = "0001_initial"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    if context.is_offline_mode():
        op.create_table(
            "simulation_runs",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("kind", sa.String(length=32), nullable=False),
            sa.Column("summary", sa.JSON(), nullable=False),
            sa.Column("iterations", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(
            "ix_simulation_runs_kind", "simulation_runs", ["kind"], unique=False
        )
        return

    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "simulation_runs" not in inspector.get_table_names():
        op.create_table(
            "simulation_runs",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("kind", sa.String(length=32), nullable=False),
            sa.Column("summary", sa.JSON(), nullable=False),
            sa.Column("iterations", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
        inspector = sa.inspect(bind)
    indexes = {index["name"] for index in inspector.get_indexes("simulation_runs")}
    if "ix_simulation_runs_kind" not in indexes:
        op.create_index(
            "ix_simulation_runs_kind", "simulation_runs", ["kind"], unique=False
        )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_simulation_runs_kind", table_name="simulation_runs")
    op.drop_table("simulation_runs")
