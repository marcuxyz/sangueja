"""Create initial schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-10 11:55:00

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create base tables for blood centers, blood types, and stock snapshots."""
    existing_tables: set[str] = set()
    if not op.get_context().as_sql:
        existing_tables = set(sa.inspect(op.get_bind()).get_table_names())

    if "blood_centers" not in existing_tables:
        op.create_table(
            "blood_centers",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("name", sa.String(length=255), nullable=False),
            sa.Column(
                "created_at",
                sa.DateTime(),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("name"),
        )

    if "blood_types" not in existing_tables:
        op.create_table(
            "blood_types",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("name", sa.String(), nullable=False),
            sa.Column(
                "created_at",
                sa.DateTime(),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("name"),
        )

    if "blood_center_stocks" not in existing_tables:
        op.create_table(
            "blood_center_stocks",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("blood_center_id", sa.Integer(), nullable=False),
            sa.Column("collected_at", sa.Date(), nullable=False),
            sa.Column(
                "created_at",
                sa.DateTime(),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            ),
            sa.ForeignKeyConstraint(
                ["blood_center_id"],
                ["blood_centers.id"],
                name="fk_blood_center",
            ),
            sa.PrimaryKeyConstraint("id"),
        )

    if "blood_stock_items" not in existing_tables:
        op.create_table(
            "blood_stock_items",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("blood_center_stock_id", sa.Integer(), nullable=False),
            sa.Column("blood_type_id", sa.Integer(), nullable=False),
            sa.Column("status", sa.String(), nullable=False),
            sa.Column(
                "created_at",
                sa.DateTime(),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            ),
            sa.Column(
                "updated_at",
                sa.DateTime(),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            ),
            sa.ForeignKeyConstraint(
                ["blood_center_stock_id"],
                ["blood_center_stocks.id"],
                name="fk_blood_center_stock",
            ),
            sa.ForeignKeyConstraint(
                ["blood_type_id"],
                ["blood_types.id"],
                name="fk_blood_type",
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint(
                "blood_center_stock_id",
                "blood_type_id",
                name="unique_stock_type",
            ),
        )


def downgrade() -> None:
    """Drop base tables."""
    op.drop_table("blood_stock_items")
    op.drop_table("blood_center_stocks")
    op.drop_table("blood_types")
    op.drop_table("blood_centers")
