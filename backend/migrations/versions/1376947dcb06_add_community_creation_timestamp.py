"""Add community creation timestamp

Revision ID: 1376947dcb06
Revises: f253ca0972dd
Create Date: 2026-12-06 21:12:43.111814

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '1376947dcb06'
down_revision = 'f253ca0972dd'
branch_labels = None
depends_on = None


def upgrade():
    # 1. Add the column as nullable.
    op.add_column(
        'communities',
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            nullable=True
        )
    )

    # 2. Populate existing records.
    op.execute(
        "UPDATE communities "
        "SET created_at = CURRENT_TIMESTAMP "
        "WHERE created_at IS NULL"
    )

    # 3. Enforce NOT NULL.
    op.alter_column(
        'communities',
        'created_at',
        existing_type=sa.DateTime(timezone=True),
        nullable=False
    )


def downgrade():
    op.drop_column('communities', 'created_at')