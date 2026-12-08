"""free-text category (role_track), ADR 0024

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-08

role_track was one of three fixed values; it becomes optional free text, at most 40
characters, shown as "Category". Batch mode copies the table (SQLite can't change a
column's type in place), keeping every row, and the three old values become labels.
Downgrade maps the labels back and refuses, changing nothing, while any other text or a
blank category is stored: the old column holds only the three values and isn't nullable.
"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_TRACKS = ("support", "fde", "other")
LABELS = {"support": "Support", "fde": "FDE", "other": "Other"}
TO_LABEL = sa.text("UPDATE application SET role_track = :label WHERE role_track = :old")
TO_OLD = sa.text("UPDATE application SET role_track = :old WHERE role_track = :label")


def upgrade() -> None:
    with op.batch_alter_table("application", schema=None) as batch_op:
        batch_op.alter_column(
            "role_track",
            existing_type=sa.Enum(*OLD_TRACKS, name="roletrack"),
            type_=sqlmodel.sql.sqltypes.AutoString(length=40),
            nullable=True,
        )
    for old, label in LABELS.items():
        op.execute(TO_LABEL.bindparams(label=label, old=old))


def downgrade() -> None:
    connection = op.get_bind()
    other = connection.scalar(
        sa.text(
            "SELECT count(*) FROM application WHERE role_track IS NULL "
            "OR role_track NOT IN ('Support', 'FDE', 'Other')"
        )
    )
    if other:
        raise RuntimeError(
            f"{other} application(s) have a category the old fixed list can't hold; export a "
            "backup and change them to Support, FDE or Other before downgrading"
        )
    for old, label in LABELS.items():
        op.execute(TO_OLD.bindparams(label=label, old=old))
    with op.batch_alter_table("application", schema=None) as batch_op:
        batch_op.alter_column(
            "role_track",
            existing_type=sqlmodel.sql.sqltypes.AutoString(length=40),
            type_=sa.Enum(*OLD_TRACKS, name="roletrack"),
            nullable=False,
        )
