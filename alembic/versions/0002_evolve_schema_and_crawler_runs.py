"""Evolve schema with center metadata, stock uniqueness, normalized status, and crawler_runs

Revision ID: 0002_evolve_schema
Revises: 0001_initial_schema
Create Date: 2026-12-10 11:56:00

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0002_evolve_schema"
down_revision: Union[str, Sequence[str], None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

STANDARD_BLOOD_TYPES = ("A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-")


def upgrade() -> None:
    """Add metadata columns, DB-level stock uniqueness, crawler_runs, and seed blood types."""
    is_offline = op.get_context().as_sql
    inspector = None if is_offline else sa.inspect(op.get_bind())

    def existing_columns(table_name: str) -> set[str]:
        if inspector is None:
            return set()
        return {col["name"] for col in inspector.get_columns(table_name)}

    def existing_uniques(table_name: str) -> set[str]:
        if inspector is None:
            return set()
        return {
            uq["name"]
            for uq in inspector.get_unique_constraints(table_name)
            if uq.get("name")
        }

    def existing_fks(table_name: str) -> set[str]:
        if inspector is None:
            return set()
        return {
            fk["name"] for fk in inspector.get_foreign_keys(table_name) if fk.get("name")
        }

    bc_cols = existing_columns("blood_centers")
    bc_columns_to_add = [
        ("slug", sa.Column("slug", sa.String(length=100), nullable=True)),
        ("uf", sa.Column("uf", sa.String(length=2), nullable=True)),
        ("city", sa.Column("city", sa.String(length=120), nullable=True)),
        ("region", sa.Column("region", sa.String(length=60), nullable=True)),
        ("parent_center_id", sa.Column("parent_center_id", sa.Integer(), nullable=True)),
        ("source_url", sa.Column("source_url", sa.Text(), nullable=True)),
        ("donation_url", sa.Column("donation_url", sa.Text(), nullable=True)),
        (
            "is_active",
            sa.Column(
                "is_active",
                sa.Boolean(),
                server_default=sa.text("true"),
                nullable=False,
            ),
        ),
    ]
    for col_name, col_def in bc_columns_to_add:
        if col_name not in bc_cols:
            op.add_column("blood_centers", col_def)

    if "uq_blood_centers_slug" not in existing_uniques("blood_centers"):
        op.create_unique_constraint(
            "uq_blood_centers_slug",
            "blood_centers",
            ["slug"],
        )
    if "fk_blood_centers_parent" not in existing_fks("blood_centers"):
        op.create_foreign_key(
            "fk_blood_centers_parent",
            "blood_centers",
            "blood_centers",
            ["parent_center_id"],
            ["id"],
        )

    if "uq_blood_center_stocks_center_date" not in existing_uniques(
        "blood_center_stocks"
    ):
        op.create_unique_constraint(
            "uq_blood_center_stocks_center_date",
            "blood_center_stocks",
            ["blood_center_id", "collected_at"],
        )

    if "normalized_status" not in existing_columns("blood_stock_items"):
        op.add_column(
            "blood_stock_items",
            sa.Column("normalized_status", sa.String(length=32), nullable=True),
        )

    existing_tables = set() if inspector is None else set(inspector.get_table_names())
    if "crawler_runs" not in existing_tables:
        op.create_table(
            "crawler_runs",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("blood_center_id", sa.Integer(), nullable=False),
            sa.Column(
                "started_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            ),
            sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("status", sa.String(length=32), nullable=False),
            sa.Column("http_status", sa.Integer(), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("duration_ms", sa.Integer(), nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            ),
            sa.ForeignKeyConstraint(
                ["blood_center_id"],
                ["blood_centers.id"],
                name="fk_crawler_runs_blood_center",
            ),
            sa.PrimaryKeyConstraint("id"),
        )

    blood_types_table = sa.table(
        "blood_types",
        sa.column("name", sa.String()),
    )
    stmt = (
        postgresql.insert(blood_types_table)
        .values([{"name": blood_type} for blood_type in STANDARD_BLOOD_TYPES])
        .on_conflict_do_nothing(index_elements=["name"])
    )
    op.execute(stmt)


def downgrade() -> None:
    """Revert evolved schema changes."""
    op.drop_table("crawler_runs")

    op.drop_column("blood_stock_items", "normalized_status")

    op.drop_constraint(
        "uq_blood_center_stocks_center_date",
        "blood_center_stocks",
        type_="unique",
    )

    op.drop_constraint(
        "fk_blood_centers_parent",
        "blood_centers",
        type_="foreignkey",
    )
    op.drop_constraint(
        "uq_blood_centers_slug",
        "blood_centers",
        type_="unique",
    )
    op.drop_column("blood_centers", "is_active")
    op.drop_column("blood_centers", "donation_url")
    op.drop_column("blood_centers", "source_url")
    op.drop_column("blood_centers", "parent_center_id")
    op.drop_column("blood_centers", "region")
    op.drop_column("blood_centers", "city")
    op.drop_column("blood_centers", "uf")
    op.drop_column("blood_centers", "slug")
