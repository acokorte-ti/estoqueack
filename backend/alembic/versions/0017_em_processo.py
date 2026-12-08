"""T09: marca "Em processo" da solicitação (Eduardo, 2026-12-08; spec v3.28): o RJ marca o que já passou para a
produção e pode desmarcar.

- solicitacao_corte.em_processo_em / em_processo_por_id: quando e quem marcou; vazio = pendente. As solicitações que
  já existem começam pendentes.

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-08
"""
import sqlalchemy as sa
from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("solicitacao_corte") as b:
        b.add_column(sa.Column("em_processo_em", sa.DateTime(timezone=True), nullable=True))
        b.add_column(sa.Column("em_processo_por_id", sa.Integer, nullable=True))
        b.create_foreign_key("fk_sol_em_processo_por", "usuario", ["em_processo_por_id"], ["id"])


def downgrade() -> None:
    with op.batch_alter_table("solicitacao_corte") as b:
        b.drop_constraint("fk_sol_em_processo_por", type_="foreignkey")
        b.drop_column("em_processo_por_id")
        b.drop_column("em_processo_em")
