"""adiciona eventos de calendario academico

Revision ID: c9a2e8f1b4d6
Revises: b7e4c1d9f2a3
Create Date: 2026-12-06 12:46:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c9a2e8f1b4d6'
down_revision: Union[str, Sequence[str], None] = 'b7e4c1d9f2a3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'eventos_calendario',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('titulo', sa.String(), nullable=False),
        sa.Column('tipo', sa.String(), nullable=False),
        sa.Column('data_inicio', sa.DateTime(timezone=True), nullable=False),
        sa.Column('data_fim', sa.DateTime(timezone=True), nullable=False),
        sa.Column('periodo_letivo', sa.String(), nullable=False),
        sa.Column('descricao', sa.String(), nullable=True),
        sa.Column('curso_id', sa.Uuid(), nullable=True),
        sa.Column('publico', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column(
            'criado_em',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_eventos_calendario_periodo_letivo',
        'eventos_calendario',
        ['periodo_letivo'],
        unique=False,
    )
    op.create_index(
        'ix_eventos_calendario_curso_id',
        'eventos_calendario',
        ['curso_id'],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index('ix_eventos_calendario_curso_id', table_name='eventos_calendario')
    op.drop_index('ix_eventos_calendario_periodo_letivo', table_name='eventos_calendario')
    op.drop_table('eventos_calendario')
