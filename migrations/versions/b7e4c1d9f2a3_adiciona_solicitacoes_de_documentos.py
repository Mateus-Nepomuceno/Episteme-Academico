"""adiciona solicitacoes de documentos academicos

Revision ID: b7e4c1d9f2a3
Revises: a32801179f4c
Create Date: 2026-12-06 12:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7e4c1d9f2a3'
down_revision: Union[str, Sequence[str], None] = 'a32801179f4c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'solicitacoes_documentos',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('protocolo', sa.Uuid(), nullable=False),
        sa.Column('usuario_id', sa.Uuid(), nullable=False),
        sa.Column('aluno_id', sa.Uuid(), nullable=False),
        sa.Column('tipo_documento', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False, server_default='PENDENTE'),
        sa.Column('observacao', sa.String(), nullable=True),
        sa.Column('arquivo_nome', sa.String(), nullable=True),
        sa.Column('arquivo_caminho', sa.String(), nullable=True),
        sa.Column('arquivo_mime', sa.String(), nullable=True),
        sa.Column('historico', sa.JSON(), nullable=False, server_default='[]'),
        sa.Column(
            'criado_em',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.Column(
            'atualizado_em',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('protocolo'),
    )
    op.create_index(
        'ix_solicitacoes_documentos_usuario_id',
        'solicitacoes_documentos',
        ['usuario_id'],
        unique=False,
    )
    op.create_index(
        'ix_solicitacoes_documentos_aluno_id',
        'solicitacoes_documentos',
        ['aluno_id'],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index('ix_solicitacoes_documentos_aluno_id', table_name='solicitacoes_documentos')
    op.drop_index('ix_solicitacoes_documentos_usuario_id', table_name='solicitacoes_documentos')
    op.drop_table('solicitacoes_documentos')
