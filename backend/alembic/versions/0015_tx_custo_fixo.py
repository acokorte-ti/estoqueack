"""Taxa de custo fixo da listagem para faturamento do SA (Eduardo, 2026-12-02).

vr.unit = PREÇO/KG × TX_CUSTO_FIXO × kg ÷ peças, como na planilha "Listagem para faturamento" (TX.C.FIXO = 1,40
desde 24/06/2024). Fica na T23 para o Admin mudar quando a taxa mudar; cada SA guarda a taxa do dia em que o
PREÇO/KG foi gravado.

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-02
"""
import sqlalchemy as sa
from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None

PARAM = sa.table("parametro", sa.column("chave", sa.String), sa.column("valor", sa.String),
                 sa.column("tipo", sa.String), sa.column("descricao", sa.String))


def upgrade() -> None:
    op.bulk_insert(PARAM, [{"chave": "TX_CUSTO_FIXO", "valor": "1,4", "tipo": "NUMERO",
                            "descricao": "Taxa de custo fixo da listagem para faturamento do SA "
                                         "(vr.unit = PREÇO/KG × taxa × kg ÷ peças)"}])


def downgrade() -> None:
    op.execute(PARAM.delete().where(PARAM.c.chave == "TX_CUSTO_FIXO"))
